export interface AuthContextValue {
    token: string | null;
    isAuthed: boolean;
    signIn: (token: string) => void;
    signOut: () => void;
}

