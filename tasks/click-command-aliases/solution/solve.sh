#!/bin/bash
# Applies the reference implementation (the oracle patch).
cd /app
git apply --whitespace=nowarn /solution/patch.diff || patch -p1 --forward < /solution/patch.diff
