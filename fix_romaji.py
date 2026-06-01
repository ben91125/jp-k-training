#!/usr/bin/env python3
"""
fix_romaji.py
用 kana 欄位重新生成 romaji，修正 JS/JSON 詞庫中的錯誤。

安裝依賴：
    pip install pykakasi json5

用法：
    python fix_romaji.py vocab.js output.js
    python fix_romaji.py vocab.js output.js --diff
"""

import json
import json5
import re
import argparse
import pykakasi

kks = pykakasi.kakasi()


def kana_to_romaji(kana: str) -> str:
    result = kks.convert(kana)
    return "".join(item["hepburn"] for item in result)


def fix_vocab_db(data: list, show_diff: bool = False):
    fixed = []
    change_count = 0

    for i, entry in enumerate(data):
        kana = entry.get("kana", "")
        old_romaji = entry.get("romaji", "")

        if not kana:
            fixed.append(entry)
            continue

        new_romaji = kana_to_romaji(kana)

        if new_romaji != old_romaji:
            change_count += 1
            if show_diff:
                kanji = entry.get("kanji", "?")
                print(f"[#{i+1}] {kanji} ({kana})")
                print(f"  舊: {old_romaji}")
                print(f"  新: {new_romaji}")

        fixed.append({**entry, "romaji": new_romaji})

    return fixed, change_count


def main():
    parser = argparse.ArgumentParser(description="修正 vocab JS/JSON 中的 romaji 欄位")
    parser.add_argument("input",  help="輸入檔路徑 (.js 或 .json)")
    parser.add_argument("output", help="輸出檔路徑")
    parser.add_argument("--diff", action="store_true", help="印出所有被修改的項目")
    args = parser.parse_args()

    print(f"📖 讀取 {args.input} ...")
    with open(args.input, encoding="utf-8") as f:
        raw = f.read()

    # 判斷是否為 JS 格式（有變數宣告）
    var_decl_match = re.search(r'^((?:export\s+)?const\s+\w+)', raw, re.MULTILINE)
    array_match = re.search(r'=\s*(\[[\s\S]*\])', raw)

    if array_match:
        # JS 格式：用 json5 直接 parse，不需要手動清洗註解或 trailing comma
        vocab_list = json5.loads(array_match.group(1))
        is_js = True
    else:
        # 純 JSON 格式
        data = json.loads(raw)
        if isinstance(data, list):
            vocab_list = data
        else:
            vocab_list = next(v for v in data.values() if isinstance(v, list))
        is_js = False

    print(f"✅ 共 {len(vocab_list)} 筆，開始轉換...")
    fixed_list, changed = fix_vocab_db(vocab_list, show_diff=args.diff)

    # 每筆一行格式
    lines = [json.dumps(entry, ensure_ascii=False) for entry in fixed_list]
    json_body = "[\n  " + ",\n  ".join(lines) + "\n]"

    with open(args.output, "w", encoding="utf-8") as f:
        if is_js:
            var_name = var_decl_match.group(1) if var_decl_match else "const VOCAB_DB"
            f.write(f"{var_name} = {json_body}\n")
        else:
            f.write(json_body + "\n")

    print(f"\n🎉 完成！修改了 {changed} / {len(vocab_list)} 筆")
    print(f"📝 輸出至 {args.output}")


if __name__ == "__main__":
    main()