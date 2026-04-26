import random
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import tensorflow as tf


def preprocess(image, label):
    image = tf.cast(image, tf.float32)
    image = tf.keras.applications.mobilenet_v2.preprocess_input(image)
    return image, label


def build_datasets(data_dir, img_size, batch_size, class_names, random_seed, augment_fn=None):
    AUTOTUNE = tf.data.AUTOTUNE

    train_ds = tf.keras.utils.image_dataset_from_directory(
        data_dir / "train",
        image_size=(img_size, img_size),
        batch_size=None,
        label_mode="categorical",
        class_names=class_names,
        seed=random_seed,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        data_dir / "val",
        image_size=(img_size, img_size),
        batch_size=None,
        label_mode="categorical",
        class_names=class_names,
        seed=random_seed,
    )

    train_pipeline = train_ds.shuffle(1000)
    if augment_fn is not None:
        train_pipeline = train_pipeline.map(augment_fn, num_parallel_calls=AUTOTUNE)
    train_ds = (
        train_pipeline
        .map(preprocess, num_parallel_calls=AUTOTUNE)
        .batch(batch_size)
        .prefetch(AUTOTUNE)
    )
    # Val is small enough to cache safely; train set is not.
    val_ds = (
        val_ds
        .map(preprocess, num_parallel_calls=AUTOTUNE)
        .cache()
        .batch(batch_size)
        .prefetch(AUTOTUNE)
    )
    return train_ds, val_ds


def build_model(img_size, num_classes, dropout=0.4):
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(img_size, img_size, 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    inputs = tf.keras.Input(shape=(img_size, img_size, 3))
    x = base_model(inputs, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(dropout)(x)
    outputs = tf.keras.layers.Dense(
        num_classes,
        activation="softmax",
        kernel_regularizer=tf.keras.regularizers.l2(1e-4),
    )(x)

    model = tf.keras.Model(inputs, outputs)
    return model, base_model


def representative_dataset_gen(data_dir, class_names, img_size, n=200):
    images = sorted(
        p
        for split in ("train", "val")
        for cls in class_names
        for p in (data_dir / split / cls).glob("*")
    )[:n]

    def gen():
        for path in images:
            raw = tf.io.read_file(str(path))
            img = tf.image.decode_image(raw, channels=3, expand_animations=False)
            img = tf.image.resize(img, [img_size, img_size])
            img = tf.cast(img, tf.float32)
            img = tf.keras.applications.mobilenet_v2.preprocess_input(img)
            yield [img[None, ...]]

    return gen


def convert_to_tflite(model, tflite_out, representative_dataset, img_size):
    # from_keras_model() and model.export() are broken with Keras 3 / TF 2.19;
    # convert from a traced concrete function instead.
    run_model = tf.function(
        lambda x: model(x, training=False),
        input_signature=[tf.TensorSpec(shape=[1, img_size, img_size, 3], dtype=tf.float32)],
    )
    concrete_func = run_model.get_concrete_function()

    converter = tf.lite.TFLiteConverter.from_concrete_functions([concrete_func], model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    converter.representative_dataset = representative_dataset
    converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    converter.inference_input_type = tf.int8
    converter.inference_output_type = tf.int8

    tflite_model = converter.convert()
    tflite_out = Path(tflite_out)
    tflite_out.parent.mkdir(parents=True, exist_ok=True)
    tflite_out.write_bytes(tflite_model)
    print(f"TFLite INT8 saved -> {tflite_out}  ({len(tflite_model) / 1024:.1f} KB)")
    return tflite_out


def compile_edgetpu(tflite_out, edgetpu_out, firmware_dest=None):
    tflite_out = Path(tflite_out)
    edgetpu_out = Path(edgetpu_out)

    out_dir = edgetpu_out.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    # Run with cwd=out_dir so the compiler writes its output there directly.
    result = subprocess.run(
        ["edgetpu_compiler", "--show_operations", tflite_out.resolve().as_posix()],
        cwd=out_dir.resolve(),
        capture_output=True,
        text=True,
    )
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)
        return None

    if firmware_dest is not None:
        dest = Path(firmware_dest) / edgetpu_out.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(edgetpu_out, dest)
        print(f"Copied {edgetpu_out} -> {dest}")

    return edgetpu_out


def prepare_dataset(
    data_dir,
    raw_dir,
    conditions=None,
    max_per_class=5000,
    val_ratio=0.2,
    random_seed=42,
):
    """
    conditions: "good"  → Day + Normal weather
                "bad"   → Night or non-Normal weather
                None    → no filter
    """
    data_dir = Path(data_dir)
    raw_dir = Path(raw_dir)

    if (data_dir / "train").exists():
        print("Train/val split already exists — skipping.")
        return

    csv_files = list(raw_dir.rglob("*.csv"))
    assert csv_files, f"No CSV found under {raw_dir}"
    csv_path = csv_files[0]
    print(f"Using label CSV: {csv_path}")

    df = pd.read_csv(csv_path)
    df["vidname"] = df["vidname"].astype(str).str.zfill(6)
    df = df.set_index("vidname")

    before = len(df)
    good = (df["timing"] == "Day") & (df["weather"] == "Normal")
    if conditions == "good":
        df = df[good]
    elif conditions == "bad":
        df = df[~good]
    print(f"CSV: {before} videos total, {len(df)} after filter")

    all_images = sorted(
        p for p in raw_dir.rglob("*")
        if p.suffix.lower() in (".jpg", ".jpeg", ".png")
    )
    print(f"Total images found: {len(all_images)}")

    def get_label(path):
        parts = path.stem.split("_")
        if len(parts) != 3:
            return None
        clip_type, vidname, frame_str = parts
        vidname = vidname.zfill(6)
        frame_idx = int(frame_str)
        if clip_type.upper() == "N":
            return None
        if vidname not in df.index:
            return None
        col = f"frame_{frame_idx}"
        if col not in df.columns:
            return None
        return int(df.at[vidname, col])

    crash_imgs, normal_imgs, skipped = [], [], 0
    for p in all_images:
        label = get_label(p)
        if label is None:
            skipped += 1
            continue
        (crash_imgs if label == 1 else normal_imgs).append(p)

    print(f"  Crash frames : {len(crash_imgs)}")
    print(f"  Normal frames: {len(normal_imgs)}")
    print(f"  Skipped      : {skipped}")

    random.seed(random_seed)
    random.shuffle(crash_imgs)
    random.shuffle(normal_imgs)

    cap = max_per_class or min(len(crash_imgs), len(normal_imgs))
    crash_imgs = crash_imgs[:cap]
    normal_imgs = normal_imgs[:cap]
    print(f"  Using {cap} per class (balanced)")

    def split_and_copy(files, cls_name):
        n_val = max(1, int(len(files) * val_ratio))
        for split, subset in [("val", files[:n_val]), ("train", files[n_val:])]:
            dest = data_dir / split / cls_name
            dest.mkdir(parents=True, exist_ok=True)
            for f in subset:
                shutil.copy(f, dest / f.name)
        print(f"  {cls_name}: {len(files) - n_val} train / {n_val} val")

    split_and_copy(crash_imgs, "crash")
    split_and_copy(normal_imgs, "no_crash")
    print(f"Data ready under {data_dir}/")
