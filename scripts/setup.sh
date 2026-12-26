#!/bin/bash
# Install what the programs need, once. Nothing goes outside the folder that holds this repository.
#
#   bash scripts/setup.sh
#
# Makes, next to the repository:  envs/miniconda (if conda is not there yet), envs/seismo (Python with the packages of
# requirements.txt) and envs/tex (the LaTeX program tectonic). About 3 GB, about 5 minutes.
set -eu
cd "$(dirname "$0")/.."
ENVS=$(cd .. && pwd)/envs
mkdir -p "$ENVS"
CONDA=$(command -v conda || echo "$ENVS/miniconda/bin/conda")
if [ ! -x "$CONDA" ]; then
    curl -fsSL -o "$ENVS/miniconda.sh" https://repo.anaconda.com/miniconda/Miniconda3-latest-$(uname -s | sed s/Darwin/MacOSX/)-$(uname -m).sh
    bash "$ENVS/miniconda.sh" -b -p "$ENVS/miniconda"
fi
[ -x "$ENVS/seismo/bin/python" ] || "$CONDA" create -y -q -p "$ENVS/seismo" --override-channels -c conda-forge python=3.11 pip
"$ENVS/seismo/bin/pip" install -q -r requirements.txt
[ -x "$ENVS/tex/bin/tectonic" ] || "$CONDA" create -y -q -p "$ENVS/tex" --override-channels -c conda-forge tectonic
"$ENVS/seismo/bin/python" -c "import obspy, numba, cartopy, netCDF4; print('ready: ObsPy', obspy.__version__)"
if [ ! -f ~/.earthscope_credentials ]; then
    echo "Next: make a free account at https://www.earthscope.org and write two lines to ~/.earthscope_credentials:"
    echo "  username=...      password=..."
fi
