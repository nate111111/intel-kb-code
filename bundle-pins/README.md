# bundle-pins

Written by `scripts/build_offline.ps1` (`scripts/bundle_pins.py`) on the build PC. Commit this folder after each build.

It lets the KB PC install from inside mirrors instead of the 3 GB bundle (route B): `install.ps1 -PipIndexUrl ... -HfEndpoint ... | -ModelMirror ... -ToolsMirror ...` checks every downloaded file against the SHA-256s here. See INSTALL.md, "Two ways in".
