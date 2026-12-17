#!/bin/zsh
set -eu
cd "${0:A:h}"
url=http://127.0.0.1:8517
ready() {
  [[ "$(curl --noproxy '*' -fsS --max-time 2 "$url/_stcore/health" 2>/dev/null)" == ok ]]
}
if ready; then
  open "$url"
  exit 0
fi
if [[ ! -x .venv/bin/python || ! -f data/processed/market.parquet ]]; then
  echo 'Missing local environment or market snapshot. See README.md for setup.'
  exit 1
fi
echo "Keep this window open while using Credit Observatory. Press Control-C to stop."
(
  for attempt in {1..45}; do
    sleep 1
    if ready; then
      open "$url"
      exit 0
    fi
  done
  echo "Dashboard did not respond. Check the messages in this window."
) &
exec .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8517 --server.headless true --browser.gatherUsageStats false
