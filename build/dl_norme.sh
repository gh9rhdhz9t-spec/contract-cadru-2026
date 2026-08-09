#!/bin/zsh
cd "$(dirname "$0")/norme"
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"
for id in 271688 275586 277745 278590 280814 284481 284991 287202 288419 288486 288536 294321 294355 296049 300315 305898 305902; do
  for try in 1 2 3 4 5; do
    [[ -f $id.html && $(stat -f%z $id.html) -gt 2000000 ]] && break
    curl -sSL --max-time 300 -A "$UA" "https://legislatie.just.ro/Public/DetaliiDocument/$id" -o $id.html
    sz=$(stat -f%z $id.html 2>/dev/null || echo 0)
    echo "$id try$try -> $sz"
    [[ $sz -gt 2000000 ]] && break
    sleep 12
  done
  sleep 4
done
echo DONE
