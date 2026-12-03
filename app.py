import streamlit as st  # 웹 화면을 만드는 라이브러리
import pandas as pd  # 표 데이터를 다루는 라이브러리

# 페이지 설정: 화면을 넓게 쓰고, 브라우저 탭에 보일 제목을 정한다
# (st.set_page_config는 항상 다른 st 명령보다 먼저 와야 한다)
st.set_page_config(page_title="매출 현황", layout="wide")


DATA_FILE = "sales_sample.csv"  # 불러올 데이터 파일 이름
REQUIRED_COLUMNS = ["date", "region", "category", "sales", "quantity"]  # 꼭 있어야 하는 열


# CSV 파일을 읽어 표(DataFrame)로 돌려주는 함수
# @st.cache_data: 처음 한 번만 파일을 읽고, 그 뒤에는 기억해 둔 결과를 재사용한다
# (조건을 바꿀 때마다 app.py가 처음부터 다시 실행되지만, 파일은 다시 읽지 않는다)
@st.cache_data
def load_data():
    df = pd.read_csv(DATA_FILE)
    return df


# 1) 파일이 없으면 빨간 에러 대신 안내를 보여 주고 멈춘다
try:
    df = load_data()  # 데이터 불러오기
except FileNotFoundError:
    st.error(
        f"데이터 파일 '{DATA_FILE}'을(를) 찾을 수 없습니다. "
        "파일 이름이 맞는지, 그리고 app.py와 같은 폴더에 있는지 확인해 주세요. "
        "터미널에서도 그 폴더로 이동한 뒤 streamlit run app.py를 실행해야 합니다."
    )
    st.stop()  # 여기서 화면 그리기를 멈춘다

# 2) 꼭 필요한 열이 빠져 있으면 어떤 열이 없는지 알려 주고 멈춘다
missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]  # 없는 열만 모으기
if missing:
    st.error(
        f"데이터 파일에 필요한 열이 없습니다: {', '.join(missing)}\n\n"
        f"필요한 열: {', '.join(REQUIRED_COLUMNS)}"
    )
    st.stop()

# 열 확인이 끝난 뒤 date 열을 날짜 형식으로 바꾼다
# (전에는 읽을 때 바로 바꿨지만, date 열이 없으면 그 자리에서 에러가 나서 순서를 바꿨다)
df["date"] = pd.to_datetime(df["date"])

# 본문 맨 위 제목과 캡션(작은 설명 글)
st.title("영업팀 매출 현황")
st.caption(f"데이터 기준: 2026년 1~10월 · 출처: {DATA_FILE}")  # 데이터 기간과 출처 파일 이름

# 왼쪽 사이드바: 조건(필터) 선택
with st.sidebar:
    st.header("조건 선택")

    # 지역: 여러 개 선택 가능, 처음에는 전체 지역이 선택된 상태
    region_list = sorted(df["region"].unique())  # 데이터에 있는 지역 목록 (가나다순)
    selected_regions = st.multiselect(
        "지역",
        region_list,
        default=region_list,
        placeholder="지역을 선택하세요",  # 아무것도 선택 안 했을 때 칸에 보이는 안내 글 ('Choose options' 대신)
    )

    # 카테고리: 드롭다운에서 하나 고르기, 맨 앞에 '전체' 추가
    category_list = ["전체"] + sorted(df["category"].unique())
    selected_category = st.selectbox("카테고리", category_list)

    # 기간: 시작일~종료일을 고르는 슬라이더 (처음에는 데이터 전체 기간)
    min_date = df["date"].min().date()  # 데이터의 첫 날짜
    max_date = df["date"].max().date()  # 데이터의 마지막 날짜
    start_date, end_date = st.slider(
        "기간",
        min_value=min_date,
        max_value=max_date,
        value=(min_date, max_date),  # 값을 두 개 주면 범위 슬라이더가 된다
        format="YYYY-MM-DD",
    )

# 조건에 맞는 줄만 골라 filtered 만들기 (원본 df는 그대로 둔다)
filtered = df[df["region"].isin(selected_regions)]  # 선택한 지역만
if selected_category != "전체":  # '전체'가 아니면 그 카테고리만
    filtered = filtered[filtered["category"] == selected_category]
filtered = filtered[
    (filtered["date"] >= pd.Timestamp(start_date))  # 시작일 이후
    & (filtered["date"] <= pd.Timestamp(end_date))  # 종료일 이전
]

# 필터 아래에 선택된 건수 표시
st.sidebar.caption(f"선택 조건: {len(filtered):,}건 / 전체 {len(df):,}건")

# 조건에 맞는 데이터가 하나도 없으면 안내만 하고 아래 화면은 그리지 않는다
# (0건이면 평균 주문액을 계산할 때 0으로 나누게 되기 때문)
if filtered.empty:
    st.warning("선택한 조건에 맞는 데이터가 없습니다. 조건을 바꿔 주세요.")
    st.stop()

# 본문 탭 두 개 만들기
tab_summary, tab_detail = st.tabs(["요약", "상세 데이터"])

with tab_summary:
    # 핵심 숫자 3개 계산하기
    total_sales = filtered["sales"].sum()  # 총 매출: sales 열을 모두 더한 값
    order_count = len(filtered)  # 주문 건수: 표의 줄 수 (한 줄 = 주문 1건)
    avg_order = total_sales / order_count  # 평균 주문액: 총 매출 ÷ 주문 건수

    # 화면을 가로로 3칸 나누고, 칸마다 숫자 카드(metric)를 하나씩 넣는다
    col1, col2, col3 = st.columns(3)
    col1.metric("총 매출", f"{total_sales:,.0f}원")  # :,.0f → 천 단위 쉼표, 소수점 없음
    col2.metric("주문 건수", f"{order_count:,}건")
    col3.metric("평균 주문액", f"{avg_order:,.0f}원")  # 소수점은 반올림해서 원 단위로

    # 월별 매출 추이 (선 그래프)
    st.subheader("월별 매출 추이")
    month = filtered["date"].dt.strftime("%Y-%m")  # 날짜를 '2026-01' 같은 월 글자로 바꾸기
    monthly = filtered.groupby(month)["sales"].sum().reset_index()  # 같은 달끼리 묶어서 매출 더한 표 (열: date, sales)
    # st.line_chart는 세로축 범위를 정할 수 없어서, 그래프 모양을 직접 적는 st.vega_lite_chart를 쓴다
    st.vega_lite_chart(
        monthly,
        {
            "mark": "line",  # 선 그래프
            "encoding": {
                "x": {"field": "date", "type": "ordinal", "title": "월"},  # 가로축: 월
                "y": {
                    "field": "sales",
                    "type": "quantitative",
                    "title": "매출(원)",  # 세로축: 매출
                    "scale": {"domainMin": 0},  # 세로축을 0부터 시작 (마이너스 없음)
                },
            },
        },
        width="stretch",  # 화면 폭에 맞춤
    )

    # 지역별 매출 (막대 그래프, 큰 순서)
    st.subheader("지역별 매출")
    region_sales = filtered.groupby("region")["sales"].sum().reset_index()  # 지역별 매출 합계 표
    # sort="-sales": 매출이 큰 지역부터 왼쪽에 놓기 (앞의 '-'가 내림차순이라는 뜻)
    st.bar_chart(region_sales, x="region", y="sales", sort="-sales")

with tab_detail:
    # 조건으로 걸러낸 데이터(filtered)를 표로 보여 주기
    # width="stretch": 화면 폭에 맞춤 / hide_index=True: 왼쪽 행 번호 숨김
    # column_config: 데이터는 그대로 두고, 화면에 보이는 열 제목과 표시 형식만 바꾼다
    st.dataframe(
        filtered,
        width="stretch",
        hide_index=True,
        column_config={
            "date": st.column_config.DateColumn("날짜", format="YYYY-MM-DD"),  # 시간 없이 날짜만
            "region": "지역",  # 글자만 넣으면 열 제목만 바뀐다
            "category": "카테고리",
            "sales": st.column_config.NumberColumn("매출(원)", format="localized"),  # 천 단위 쉼표
            "quantity": "수량",
        },
    )

# 화면 맨 아래 (탭 밖이라 어느 탭에서든 보인다): 경영 판단 한두 문장
# 고정 문장이 아니라 지금 선택한 조건(filtered)의 숫자로 문장을 만든다
st.divider()  # 가로 구분선
st.subheader("이 화면으로 내릴 수 있는 경영 판단")

# 요약 탭에서 이미 계산한 region_sales(지역별 합계), monthly(월별 합계)를 다시 쓴다
sentences = []  # 조건에 맞는 문장만 모아서 마지막에 이어 붙인다

if len(region_sales) > 1:  # 지역이 두 곳 이상일 때만 지역끼리 비교한다
    top = region_sales.sort_values("sales", ascending=False).iloc[0]  # 매출 1위 지역 한 줄
    top_share = top["sales"] / total_sales * 100  # 1위 지역이 전체 매출에서 차지하는 비율(%)
    sentences.append(
        f"매출 1위 지역은 {top['region']}(전체의 {top_share:.0f}%)이므로, "
        f"재고와 영업 인력을 {top['region']}에 우선 배치하는 것을 검토할 수 있습니다."
    )

if len(monthly) > 1:  # 달이 두 개 이상일 때만 최고·최저 달을 비교한다
    best = monthly.sort_values("sales", ascending=False).iloc[0]  # 매출이 가장 높은 달
    worst = monthly.sort_values("sales").iloc[0]  # 매출이 가장 낮은 달
    worst_ratio = worst["sales"] / best["sales"] * 100  # 최저 달이 최고 달의 몇 % 수준인지
    best_month = f"{int(best['date'][5:])}월"  # '2026-04' → '4월'
    worst_month = f"{int(worst['date'][5:])}월"
    sentences.append(
        f"매출이 가장 낮은 {worst_month}은 가장 높은 {best_month}의 {worst_ratio:.0f}% 수준이므로, "
        f"{worst_month} 같은 시기에 할인·판촉을 검토할 수 있습니다."
    )

if not sentences:  # 지역도 한 곳, 기간도 한 달이면 비교할 것이 없다
    sentences.append("비교할 지역이나 기간이 하나뿐이라 판단을 내리기 어렵습니다. 조건을 넓혀 보세요.")

st.info(" ".join(sentences))  # 문장들을 띄어쓰기로 이어서 파란 안내 상자로 보여 주기
