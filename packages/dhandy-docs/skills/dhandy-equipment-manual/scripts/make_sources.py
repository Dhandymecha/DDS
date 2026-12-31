# assets/iso7010/iso7010.json에서 SOURCES.md를 다시 만든다(사용 조건이 붙은 기호의 저작자·조건이 빠지지 않게 목록과 한 곳에서 관리한다).
# 사용: python -I make_sources.py
import json, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
D = pathlib.Path(__file__).resolve().parents[1] / "assets" / "iso7010"
man = json.loads((D / "iso7010.json").read_text(encoding="utf-8"))
head = """# ISO 7010 안전 기호 파일 출처와 사용 조건

- 기호 번호와 영어 이름은 ISO 7010:2019 목록을 옮긴 Wikipedia 「ISO 7010」 문서에서 확인했고, 그림 파일의 번호·저작권 표시는 Wikimedia Commons 파일 쪽에서 확인했다(2026-12-30).
- ISO 온라인 열람 서비스(iso.org/obp)는 자동 접속이 막혀 ISO 원문을 직접 보지 못했다. 번호와 이름은 위 두 공개 자료가 서로 맞는 것만 썼다. 정식 문서로 쓰기 전에 ISO 원문과 한 번 더 대조한다.
- 파일은 Commons 원본을 고치지 않고 그대로 두었다. 다시 그리거나 비슷하게 만든 그림은 없다.
- 이 파일들은 기호 그림일 뿐이며, 설비가 ISO 7010을 따른다는 인증·적합 주장이 아니다.
- 사용 조건이 붙은 기호(퍼블릭 도메인이 아닌 것)는 맨 위 표에 따로 모았다. 이 기호를 쓰는 매뉴얼은 빌드할 때 부록 「그림 출처」 표와 안전 기호 표 아래에 저작자와 조건이 자동으로 들어간다(`@기호출처`, `@안전표지`). 같은 번호의 퍼블릭 도메인 그림이 Commons에 있는지 2026-12-30에 찾았으나 없어서 이 그림을 쓴다. 나중에 퍼블릭 도메인 그림이 생기면 파일과 iso7010.json의 license 칸만 바꾸면 표시가 저절로 사라진다.
"""
pd = lambda m: m.get("license", "").lower().startswith("public domain")
cond = lambda m: "퍼블릭 도메인(Commons 표시)" if pd(m) else f"저작자 표시 필요({m['license']}, 저작자 {m['author']}). 같은 조건으로 공유한다. 이 표와 매뉴얼 부록·안전 기호 표 아래에 저작자와 조건을 적는다"
row = lambda c, m: f"| {c} | {m['en']} | {m['ko']} | {m['source']} | {cond(m)} | {m['author']} |"
H = ["| 번호 | ISO 이름(영어) | 한국어 이름 | 파일 쪽 | 사용 조건 | 만든 이 |", "|---|---|---|---|---|---|"]
lic = [c for c, m in man.items() if not pd(m)]
out = [head, "## 사용 조건이 붙은 기호", ""] + H + [row(c, man[c]) for c in lic] + ["", "## 전체 목록", ""] + H + [row(c, m) for c, m in man.items()]
out += ["", "참고: Commons의 ASR A1.3 쪽은 W018을 「Remotely started equipment」로 적는다. ISO 7010 목록의 「Automatic start-up」을 따랐다.", ""]
(D / "SOURCES.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
print("SOURCES.md 갱신:", len(man), "개, 사용 조건 있는 기호", lic)
