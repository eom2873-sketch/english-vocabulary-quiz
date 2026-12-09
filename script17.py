import streamlit as st
import pandas as pd
import random
import platform
import matplotlib.pyplot as plt
from matplotlib import font_manager, rc


# 1. 한글 및 영어 폰트 깨짐 방지 설정 함수
def set_korean_font():
    os_name = platform.system()
    if os_name == 'Windows':
        rc('font', family='Malgun Gothic')
    elif os_name == 'Darwin':  # macOS
        rc('font', family='AppleGothic')
    else:  # Linux 등 기타 환경
        for font_path in font_manager.findSystemFonts():
            if 'NanumGothic' in font_path:
                font_manager.fontManager.addfont(font_path)
        font_list = [f.name for f in font_manager.fontManager.ttflist]
        if 'NanumGothic' in font_list:
            rc('font', family='NanumGothic')
    plt.rcParams['axes.unicode_minus'] = False  # 마이너스 기호 깨짐 방지


# 2. 세션 상태(Session State) 초기화 함수
def init_session_state():
    if 'vocab_df' not in st.session_state:
        # 기본 예시 단어 데이터
        st.session_state.vocab_df = pd.DataFrame([
            {"word": "apple", "meaning": "사과"},
            {"word": "persist", "meaning": "지속하다"},
            {"word": "ambiguous", "meaning": "모호한"},
            {"word": "inevitable", "meaning": "피할 수 없는"}
        ])
    if 'card_idx' not in st.session_state:
        st.session_state.card_idx = 0
    if 'is_flipped' not in st.session_state:
        st.session_state.is_flipped = False
    if 'quiz_questions' not in st.session_state:
        st.session_state.quiz_questions = []
    if 'quiz_submitted' not in st.session_state:
        st.session_state.quiz_submitted = False
    if 'wrong_df' not in st.session_state:
        st.session_state.wrong_df = pd.DataFrame(columns=["word", "meaning"])
    if 'quiz_result' not in st.session_state:
        st.session_state.quiz_result = None  # (맞힌 개수, 전체 개수) 저장


# 3. 단어 추가 및 CSV 파일 업로드 처리 UI 함수
def render_upload_section():
    st.header("1. 단어장 파일 업로드 및 직접 입력")
    col1, col2 = st.columns(2)

    # CSV 파일 업로드 (열 이름: word, meaning 권장)
    with col1:
        uploaded_file = st.file_uploader("CSV 파일 업로드 (열: word, meaning)", type=["csv"])
        if uploaded_file is not None:
            try:
                try:
                    new_df = pd.read_csv(uploaded_file, encoding="utf-8-sig", dtype=str)
                except UnicodeDecodeError:
                    uploaded_file.seek(0)
                    new_df = pd.read_csv(uploaded_file, encoding="cp949", dtype=str)
                # 열 이름을 표준화 (첫 번째 열을 word, 두 번째 열을 meaning으로 처리)
                new_df = new_df.iloc[:, :2]
                new_df.columns = ["word", "meaning"]
                new_df.dropna(inplace=True)
                st.session_state.vocab_df = pd.concat([st.session_state.vocab_df, new_df],
                                                      ignore_index=True).drop_duplicates(subset=["word"])
                st.success("CSV 단어가 단어장에 추가되었습니다!")
            except Exception as e:
                st.error(f"파일 읽기 오류: {e}")

    # 단어 직접 입력 폼
    with col2:
        with st.form("add_word_form", clear_on_submit=True):
            word_input = st.text_input("영어 단어")
            meaning_input = st.text_input("한국어 뜻")
            submitted = st.form_submit_button("단어 추가")
            if submitted and word_input.strip() and meaning_input.strip():
                new_row = pd.DataFrame([{"word": word_input.strip(), "meaning": meaning_input.strip()}])
                st.session_state.vocab_df = pd.concat([st.session_state.vocab_df, new_row],
                                                      ignore_index=True).drop_duplicates(subset=["word"])
                st.success(f"'{word_input}' 추가 완료!")


# 4. 등록된 단어장 출력 및 관리 UI 함수
def render_vocab_list():
    st.header("2. 등록된 단어장")
    df = st.session_state.vocab_df
    st.write(f"총 **{len(df)}**개의 단어가 등록되어 있습니다.")
    st.dataframe(df, use_container_width=True, height=200)


# 5. 클릭하여 뒤집는 단어 암기 카드 UI 함수
def render_flashcard():
    st.header("3. 단어 암기 카드")
    df = st.session_state.vocab_df
    if df.empty:
        st.warning("등록된 단어가 없습니다.")
        return

    # 인덱스 범위 보정
    st.session_state.card_idx %= len(df)
    current_row = df.iloc[st.session_state.card_idx]

    # 카드 앞면(단어) 또는 뒷면(뜻) 텍스트 결정
    display_text = current_row['meaning'] if st.session_state.is_flipped else current_row['word']
    sub_label = "한국어 뜻 (클릭하여 단어 보기)" if st.session_state.is_flipped else "영어 단어 (클릭하여 뜻 확인)"

    # 카드 UI 스타일링 및 클릭 버튼
    st.markdown(
        f"<div style='text-align:center; color:gray; font-size:14px;'>{st.session_state.card_idx + 1} / {len(df)} - {sub_label}</div>",
        unsafe_allow_html=True)
    if st.button(f"\n\n### {display_text}\n\n", key="flip_card_btn", use_container_width=True):
        st.session_state.is_flipped = not st.session_state.is_flipped
        st.rerun()

    # 이전 / 다음 카드 이동 버튼
    prev_col, next_col = st.columns(2)
    if prev_col.button("⬅️ 이전 단어", use_container_width=True):
        st.session_state.card_idx = (st.session_state.card_idx - 1) % len(df)
        st.session_state.is_flipped = False
        st.rerun()
    if next_col.button("다음 단어 ➡️", use_container_width=True):
        st.session_state.card_idx = (st.session_state.card_idx + 1) % len(df)
        st.session_state.is_flipped = False
        st.rerun()


# 6. 퀴즈 문제 생성 헬퍼 함수
def generate_quiz_data(source_df, quiz_type, num_questions):
    sampled_df = source_df.sample(n=min(num_questions, len(source_df))).reset_index(drop=True)
    all_meanings = st.session_state.vocab_df['meaning'].tolist()
    questions = []

    for _, row in sampled_df.iterrows():
        q_item = {"word": row['word'], "answer": row['meaning'], "type": quiz_type}
        if quiz_type == "객관식":
            # 오답 보기 최대 3개 추출
            wrong_choices = [m for m in all_meanings if m != row['meaning']]
            distractors = random.sample(wrong_choices, min(3, len(wrong_choices)))
            options = distractors + [row['meaning']]
            random.shuffle(options)
            q_item["options"] = options
        questions.append(q_item)
    return questions


# 7. 영어 단어 퀴즈 출제 및 채점 UI 함수
def render_quiz_section(source_df, section_title="4. 영어 단어 퀴즈", key_prefix="main"):
    st.header(section_title)
    if len(source_df) < 1:
        st.info("퀴즈를 진행할 단어가 없습니다.")
        return

    # 퀴즈 유형 및 문제 수 설정
    col1, col2, col3 = st.columns([2, 2, 1])
    quiz_type = col1.selectbox("퀴즈 유형", ["객관식", "주관식"], key=f"{key_prefix}_type")
    max_q = len(source_df)
    num_q = col2.number_input("문제 수", min_value=1, max_value=max_q, value=min(5, max_q), key=f"{key_prefix}_num")

    if col3.button("퀴즈 생성", key=f"{key_prefix}_gen", use_container_width=True):
        st.session_state[f"{key_prefix}_questions"] = generate_quiz_data(source_df, quiz_type, num_q)
        st.session_state[f"{key_prefix}_submitted"] = False

    questions = st.session_state.get(f"{key_prefix}_questions", [])
    if not questions:
        return

    # 퀴즈 풀이 폼
    with st.form(f"{key_prefix}_quiz_form"):
        user_answers = []
        for idx, q in enumerate(questions):
            st.markdown(f"**Q{idx + 1}. `{q['word']}` 의 뜻은?**")
            if q['type'] == "객관식":
                ans = st.radio("보기 선택", q['options'], key=f"{key_prefix}_q_{idx}", label_visibility="collapsed")
            else:
                ans = st.text_input("뜻 입력", key=f"{key_prefix}_q_{idx}", label_visibility="collapsed")
            user_answers.append(ans)

        submit_btn = st.form_submit_button("정답 제출 및 채점")

    # 채점 처리
    if submit_btn:
        st.session_state[f"{key_prefix}_submitted"] = True
        correct_count = 0
        wrong_records = []

        for q, u_ans in zip(questions, user_answers):
            is_correct = (u_ans.strip() == q['answer'].strip()) if u_ans else False
            if is_correct:
                correct_count += 1
            else:
                wrong_records.append({"word": q['word'], "meaning": q['answer']})

        # 메인 퀴즈일 경우 결과 및 오답 노트 업데이트
        if key_prefix == "main":
            st.session_state.quiz_result = (correct_count, len(questions))
            if wrong_records:
                new_wrong_df = pd.DataFrame(wrong_records)
                st.session_state.wrong_df = pd.concat([st.session_state.wrong_df, new_wrong_df],
                                                      ignore_index=True).drop_duplicates(subset=["word"])

        # 채점 상세 피드백 출력
        accuracy = (correct_count / len(questions)) * 100
        st.success(f"채점 완료! 정답률: **{accuracy:.1f}%** ({correct_count} / {len(questions)})")
        for idx, (q, u_ans) in enumerate(zip(questions, user_answers)):
            if u_ans and u_ans.strip() == q['answer'].strip():
                st.write(f"✅ Q{idx + 1} ({q['word']}): 정답 ({q['answer']})")
            else:
                st.write(f"❌ Q{idx + 1} ({q['word']}): 오답 (입력: {u_ans or '미입력'} / 정답: **{q['answer']}**)")


# 8. 학습 결과(정답 및 오답 비율) 시각화 함수
def render_visualization():
    st.header("5. 학습 결과 시각화")
    if st.session_state.quiz_result is None:
        st.info("퀴즈를 먼저 완료하면 정답/오답 비율 그래프가 표시됩니다.")
        return

    correct, total = st.session_state.quiz_result
    wrong = total - correct
    accuracy = (correct / total) * 100

    st.metric(label="최종 퀴즈 정답률", value=f"{accuracy:.1f}%", delta=f"정답 {correct}개 / 오답 {wrong}개")

    # Matplotlib 원형 차트(Pie Chart) 생성
    fig, ax = plt.subplots(figsize=(5, 3))
    labels = [f"정답 (Correct)\n{correct}개", f"오답 (Wrong)\n{wrong}개"]
    sizes = [correct, wrong]
    colors = ["#4CAF50", "#FF5252"]

    # 값이 0인 항목의 라벨 겹침 방지
    filtered_labels = [l for l, s in zip(labels, sizes) if s > 0]
    filtered_sizes = [s for s in sizes if s > 0]
    filtered_colors = [c for c, s in zip(colors, sizes) if s > 0]

    ax.pie(filtered_sizes, labels=filtered_labels, autopct="%1.1f%%", startangle=90, colors=filtered_colors)
    ax.set_title("영어 단어 퀴즈 정답 및 오답 비율")
    st.pyplot(fig)
    plt.close(fig)


# 9. 오답 노트 및 오답 복습 퀴즈 UI 함수
def render_wrong_note_section():
    st.header("6. 오답 복습")
    wrong_df = st.session_state.wrong_df
    if wrong_df.empty:
        st.info("현재 오답 노트에 등록된 틀린 단어가 없습니다.")
        return

    st.subheader("📌 오답 노트 목록")
    st.dataframe(wrong_df, use_container_width=True)

    if st.button("오답 노트 초기화"):
        st.session_state.wrong_df = pd.DataFrame(columns=["word", "meaning"])
        st.rerun()

    # 오답 단어로만 구성된 복습 퀴즈 실행 (기존 퀴즈 함수 재사용)
    render_quiz_section(wrong_df, section_title="🔄 오답 복습 퀴즈", key_prefix="review")


# 10. 메인 애플리케이션 실행 함수
def main():
    st.set_page_config(page_title="영어 단어장 & 퀴즈", layout="centered")
    st.title("📘 나만의 영어 단어장 및 퀴즈 앱")

    set_korean_font()
    init_session_state()

    # 요구사항 배치 순서대로 화면 렌더링
    render_upload_section()
    st.divider()
    render_vocab_list()
    st.divider()
    render_flashcard()
    st.divider()
    render_quiz_section(st.session_state.vocab_df, section_title="4. 영어 단어 퀴즈", key_prefix="main")
    st.divider()
    render_visualization()
    st.divider()
    render_wrong_note_section()


if __name__ == "__main__":
    main()