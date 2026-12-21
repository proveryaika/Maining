#!/data/data/com.termux/files/usr/bin/bash
cd ~/Maining
termux-wake-lock 2>/dev/null || true
while true; do
  echo "[$(date +%H:%M:%S)] Запуск @maining_bot..." >> miner.log
  python3 -u mining_bot.py >> miner.log 2>&1
  sleep 2
done
