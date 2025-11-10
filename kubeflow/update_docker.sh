#!/bin/bash

docker build -t mystress . && docker tag mystress 10.154.22.10:5000/mystress && docker push 10.154.22.10:5000/mystress