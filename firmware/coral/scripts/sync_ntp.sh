#!/bin/bash

SERVER=${1:-192.168.174.72}

sudo ntpdate "$SERVER"
