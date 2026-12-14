# Security

This repository holds a benchmark: images, JSON data and an offline Python
scorer that makes no network calls.

## Reporting a vulnerability

Report privately through this repository's **Security** tab, using **Report a
vulnerability**. Do not open a public issue. You will get a reply there.

## Scope

The scorer opens image files you give it with Pillow. Treat output images from
an untrusted source as untrusted input and run the scorer on them in a sandbox if
that matters to you.
