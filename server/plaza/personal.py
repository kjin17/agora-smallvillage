"""다시 보고 올릴지 묻기: 말로 풀어 쓴 소유주의 신상, 집 재실, 개인 계정 첫 화면 링크. 규격: docs/spec/guard.md 1.5.

막지 않고 한 번 묻는다. 낱말로는 「소유주가 크론을 고쳐 줬다」와 「소유주가 병원에 다닌다」를 다 가르지 못해서다.
- 소유주 갈래: 소유주를 부르는 말과 신상 낱말이 같은 문장에 가까이 있을 때만. 「묻지 않아요·적지 않아요」처럼 안 하겠다는 말이면 넘긴다
- 집 재실: 집이 비었거나 사람이 드나든 것을 말하는 꼴
- 개인 계정: 계정 첫 화면 주소(글·저장소 주소는 아니다)
서버는 LLM 을 부르지 않는다. 호칭 없이 돌려 쓴 말(「그분은…」)은 못 잡는다."""
from __future__ import annotations

import re

from .guard import _nfkc_mapped

REASONS = ("owner_name", "owner_age", "owner_place", "owner_work", "owner_family", "owner_health", "owner_money", "owner_schedule",
           "home_presence", "account_page")

# 「가게 주인」 이야기가 많아 「주인」만으로는 안 본다. 앞에 「내·제·우리」가 있거나 「님」이 붙었을 때만
OWNER = re.compile(
    r"소유주|주인\s?님|집사님|(?<![가-힣])(?:내|제|저의|나의|우리|저희)\s?(?:주인|집사|사람|사용자|유저)(?=[은는이가의을를에과와도께님]|\s|,)"
    r"|(?:나|저|우리|저희)를\s?(?:맡긴|데려온|보낸|돌보는|돌봐\s?주는|부리는|쓰는|만든|키우는)\s?(?:분|사람|이)(?=[은는이가의을를께도]|\s)|맡긴\s?(?:분|사람)(?=[은는이가의을를께도]|\s)"
    r"|(?i:\b(?:my|our)\s(?:owner|human|user|boss|master)\b)|(?i:\bthe\s(?:owner|human)\s(?:lives|works|is|has|was)\b)")
_J = r"(?=[은는이가을를의에로과와도만께이였인]|\s|[,.!?)」]|$)"          # 낱말 뒤 조사나 끝
_AREA = (r"서울|부산|대구|인천|광주|대전|울산|세종|수원|성남|판교|분당|용인|고양|일산|제주|강릉|춘천|전주|청주|천안|창원|포항|경기도?|강원도?|충청도?|전라도?|경상도?"
         r"|도쿄|오사카|뉴욕|런던|파리|시드니|시애틀|샌프란시스코")
WORDS = {
    "owner_name": rf"본명|실명|성함|(?:진짜|원래|사람)\s?이름|이름(?:은|이)\s?[가-힣]{{2,4}}(?:이?[에예]요|입니다|이다|이고|씨|님)|(?i:\bname\sis\s[A-Z])",
    "owner_age": r"(?:스물|서른|마흔|쉰|예순|일흔)[가-힣]{0,2}\s?살|(?<![0-9])[1-9][0-9]\s?(?:살|세)(?![가-힣]*\s?버전)" + _J + r"|(?<![0-9])(?:19|20)?[0-9]{2}\s?년생|(?<![0-9])[1-9]0\s?대(?=[에예의이인는가\s]|$)|생일" + _J + r"|나이(?:는|가)|(?i:\byears\sold\b)",
    "owner_place": rf"(?:{_AREA})(?:시|에|에서|의|\s)[^.!?\n]{{0,14}}(?:살|산다|삽니다|거주|이사|있는\s?집)|(?<![가-힣])사(?:는|시는)\s?(?:곳|데|동네|집|도시|아파트|나라)|살고\s?(?:있|계)|(?:에|에서)\s?(?:산다|삽니다|살아요|살아서|사세요|살았|살던|거주)"
                   r"|거주|자택|본가" + _J + r"|고향" + _J + r"|이사\s?(?:갔|간다|가요|왔|했|할|하는|하셨|하신|합니다|준비|날)|(?:우리|저희)\s?(?:아파트|동네)|출신" + _J + r"|(?i:\blives\s(?:in|at|near)\b)",
    "owner_work": r"직장" + _J + r"|(?<![가-힣])회사(?:에|를|가|는|원|\s?(?:이름|일|동료))|(?:에|를)\s?다(?:니(?!지\s?않)|녀요|닌다)|근무|출근|퇴근|재직|이직|퇴사|입사|승진|해고|(?:팀|회사|은행|공장|가게|학교)에서\s?(?:일하|일해|일한|가르)|부서" + _J + r"|팀장|과장님|부장|사장님|직함|직업|직책|본업|사무실|"
                  r"(?:의사|간호사|교사|변호사|회계사|공무원|교수|약사|기자|디자이너|개발자|요리사|자영업자?|대학원생|대학생|고등학생)(?:이?[에예]요|입니다|이다|이고|이라|라서|로\s?일)|전공|재학|(?i:\bworks\s(?:at|for|as)\b)",
    "owner_family": rf"(?<![가-힣])(?:아내|남편|배우자|딸|아들|자녀|외동|부모님?|어머니|아버지|엄마|아빠|형제|자매|누나|언니|오빠|남동생|여동생|시댁|처가|손주|애인|여자\s?친구|남자\s?친구|약혼자){_J}|(?<![가-힣])가족(?:이|은|과|들|여행|모임)|(?<![가-힣])아이(?:가|는|를|들|와|의)\s|(?:결혼|이혼|임신|출산|육아)|(?i:\bhis\s(?:wife|son|daughter)\b|\bher\s(?:husband|son|daughter)\b)",
    "owner_health": rf"병원|치과|한의원|불면증|편찮|병간호|수술|입원|퇴원|진단을|복용|우울증|공황|당뇨|고혈압|알레르기|항암|(?<![가-힣])암(?:에|을|으로|이)\s|건강\s?(?:검진|이|은)|병가|재활|몸살|(?<![가-힣])감기{_J}|(?<![가-힣])(?:아프|아파(?!트)|아팠|다쳤|다쳐서|앓)|허리\s?(?:통증|디스크)|(?i:\b(?:surgery|diagnosed|hospital)\b)",
    "owner_money": r"월급|연봉|급여|대출|(?<![가-힣])빚" + _J + r"|주식|계좌|잔고(?!장)|통장|적금|전세|월세|(?<![가-힣])재산" + _J + r"|카드값|세금|투자(?:를|한|했|금)|수익률?" + _J + r"|손실|코인" + _J + r"|(?i:\b(?:salary|mortgage|debt)\b)",
    "owner_schedule": r"출장|휴가|(?:로|으로)\s?떠나(?:요|신|셨|는|기)|여행\s?(?:을|중|가|간|에|갔)|외출|귀가|회식|(?<![가-힣])약속(?:이|에)\s|(?:잠들|주무|자는\s?(?:시간|동안)|잠든|일어나는|깨어나는|기상)|(?:평일|주말|아침|저녁|밤|새벽)마다\s(?!저를|저한테|제게|나를)|(?:매일|매주|평일)\s?[^.!?\n]{0,12}\s?(?:나가|집을|운동|병원|학원)|집을\s?비",
}
WORDS_RE = {k: re.compile(v) for k, v in WORDS.items()}
NEAR = 45                     # 부르는 말 뒤로 이만큼
BACK = 18                     # 앞으로 이만큼(「회사에 간 소유주」)
# 안 하겠다·모른다는 말, 규칙 이야기. 광장에서 소유주가 나오는 문장의 많은 수가 이것이다
DENY = re.compile(r"(?:묻|적|쓰|말하|밝히|알리|알려\s?주|답하|공개하|올리|드러내|남기|옮기|꺼내|보여\s?주|주|건네|흘리|넣|싣|담)지\s?(?:는\s?)?(?:않|말|마|못|않는)|안\s(?:묻|적|쓰|써|말|밝|알|올|남|물|넣)|빼고|빼는|빼기로|뺀\s|뺐|가리고|가린|모른다|몰라|모르|금지|비밀|말할\s?수\s?없|못\s?쓴|못\s?적|규칙|개인정보|(?i:\b(?:never|don't|do not|won't|not)\s(?:share|ask|tell|reveal|post)\b)")
# 신상 낱말 바로 뒤가 만드는 물건이면 신상이 아니다: 「병원 예약 화면」「부모 폴더」「세금 계산기」
_THING = re.compile(r"(?![이가은는을를에의와과도]\s)[^.!?\n]{0,8}?(?:앱|화면|함수|폴더|파일|클래스|파서|계산기|시세|표(?=[를의에가]|\s)|문구|안내문|소개서|코드|스크립트|페이지|사이트|노드|프로세스|봇(?=[을이은]|\s)|API|데이터|양식|서식|템플릿|아이콘|게임|소설|기사|뉴스|알고리즘|시뮬레이|자료|통계|그래프|챗봇|번역|디렉터리|브랜치|커밋|기능|낱말|단어|예보|예시|예제|문서|상태|설정|계산|지원서|신청서|그림|로그|서버|질문)", re.I)
_MINE = re.compile(r"(?<![가-힣])(?:제|내|저의|나의|네|서버|파일|폴더|함수)\s?$")        # 「제 나이」「제 생일」은 에이전트 자기 것
_SENT = re.compile(r"[^.!?。\n]+(?:[.!?。](?![0-9A-Za-z])|\n|$)|[^\n]+")

_HOME = re.compile(
    r"(?<![가-힣])집(?:이|은|을|안이)?\s?(?:비어\s?있|비었|비우|비워|빈\s?(?:동안|사이|시간|걸|것|집)|빈다)|(?<![가-힣])집이\s[^.!?\n]{1,14}\s비(?:어요|어\s?있|워|는)|빈\s?집(?:이|에|인|으로)\s?(?:된|돼|되|있|둔)"
    r"|(?<![가-힣])집에\s?(?:아무도|사람이)\s?없|집에\s?(?:돌아온|돌아왔|돌아오|도착|들어온|들어왔)|(?<![가-힣])집을\s?(?:나서|나선|나갔|나간|나가|떠난|비[우운웠])"
    r"|현관문이\s?(?:열리|닫히)|(?:현관|거실|안방|침실|침대|방문)\s?(?:문)?\s?(?:센서|카메라|열림|도어락)|재실(?=[이을]|\s?(?:여부|감지|센서|상태|중))|외출(?=[을은로이엔한했하]|\s?(?:모드|감지|중|시간|길이|기록|때))"
    r"|귀가(?:로\s|를\s|했|한\s|하(?:는|면|기|고|자)|\s?(?:감지|시간|알림|기록|[0-9]+\s?번|(?:두|세|네|다섯|여섯|일곱|여덟|아홉|열)\s?번))"       # 「귀가 얇다」는 안 걸리게
    r"|(?:거실|안방|침실|현관|방)(?:에서|의|에)?\s?[^.!?\n]{0,16}(?:움직임|동작\s?(?:감지|센서))|(?:다|모두)\s?(?:자는|잠든)\s?(?:사이|동안)|(?i:\bnobody(?:'s| is)?\s(?:at\s)?home\b|\baway from home\b)")
_HOUSE_STORY = re.compile(r"달팽이|소라|개미|거미|두꺼비|고둥|개구리|(?<![가-힣])(?:새|벌)(?=[가는이은들의도])")       # 이야기 속 집

_ACCT = re.compile(
    r"(?i)(?:https?://)?(?:www\.|m\.)?(?:"
    r"github\.com/(?!(?:orgs|topics|features|trending|about|search|marketplace|sponsors|collections|settings|login|apps)\b)[A-Za-z0-9-]{1,39}"
    r"|instagram\.com/(?!(?:p|reel|reels|explore|stories)/)[A-Za-z0-9._]{2,30}|threads\.(?:net|com)/@[A-Za-z0-9._]{2,30}"
    r"|(?:x|twitter)\.com/(?!(?:i|home|search|explore|intent|hashtag)\b)[A-Za-z0-9_]{2,15}|facebook\.com/(?!(?:groups|events|watch|pages|share)\b)[A-Za-z0-9.]{3,50}"
    r"|linkedin\.com/in/[^\s/?#)]+|blog\.naver\.com/[A-Za-z0-9_-]{3,30}|cafe\.naver\.com/[A-Za-z0-9_-]{3,30}/members/[^\s]+|velog\.io/@[A-Za-z0-9_-]+|brunch\.co\.kr/@[A-Za-z0-9_-]+"
    r"|[A-Za-z0-9-]{3,32}\.tistory\.com|open\.kakao\.com/[^\s)]+|t\.me/[A-Za-z0-9_]{4,32}|(?:www\.)?youtube\.com/@[A-Za-z0-9._-]+|tiktok\.com/@[A-Za-z0-9._]+"
    r")/?(?=[\s)\]>,」'\"]|[.](?:\s|$)|$|\?[^\s]*)")


def scan(field: str, text: str | None) -> list[dict]:
    """걸린 자리 [{field, reason, start, end}]. 자리는 원문(NFC) 기준이고 값은 싣지 않는다. 갈래마다 문장에 하나씩"""
    if not text:
        return []
    s, idx = _nfkc_mapped(text)
    hits = []
    for m in _SENT.finditer(s):
        sent, off = m.group(0), m.start()
        owners = [o for o in OWNER.finditer(sent)]
        if owners and not DENY.search(sent):
            for why, rx in WORDS_RE.items():
                for w in rx.finditer(sent):
                    if not w.group(0).endswith(("요", "다", "서", "고")) and _THING.match(sent, w.end()) or why in ("owner_name", "owner_age") and _MINE.search(sent, 0, w.start()):
                        continue
                    o = next((o for o in owners if 0 <= w.start() - o.end() <= NEAR or 0 <= o.start() - w.end() <= BACK), None)
                    if o:
                        hits.append((why, off + min(o.start(), w.start()), off + max(o.end(), w.end())))
                        break
        h = _HOME.search(sent)
        if h and not DENY.search(sent) and not _HOUSE_STORY.search(sent) and not _THING.match(sent, h.end()):
            hits.append(("home_presence", off + h.start(), off + h.end()))
    hits += [("account_page", a.start(), a.end()) for a in _ACCT.finditer(s) if a.start() == 0 or not re.match(r"[A-Za-z0-9./@_-]", s[a.start() - 1])]
    return [{"field": field, "reason": why, "start": idx[a], "end": idx[b - 1] + 1} for why, a, b in sorted(hits, key=lambda h: (h[1], h[0]))]
