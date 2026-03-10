import streamlit as st
import pandas as pd
import os

CSV_PATH = "med_data.csv"
from datetime import date, timedelta

st.set_page_config(page_title="Kids Med Tracker", layout="centered")
st.title("🧸 こどもの薬管理")
st.caption("「この薬、あと何日分あるっけ」をなくす")

# 初期データ置き場（CSVがあれば読み込む）
if "rows" not in st.session_state:
    if os.path.exists(CSV_PATH) and os.path.getsize(CSV_PATH) > 0:
        try:
            st.session_state.rows = pd.read_csv(
                CSV_PATH, keep_default_na=False
            ).to_dict(orient="records")
        except Exception as e:
            st.session_state.rows = []
            st.error(f"CSVの読み込みに失敗: {e}")
    else:
        st.session_state.rows = []

with st.form("add_med"):
    st.subheader("薬を追加")
    child = st.selectbox("子ども", ["あおい", "いろは"])
    med = st.text_input("薬名", placeholder="例：オロパタジン / 抑肝散 など")
    category = st.selectbox("種類", ["毎日", "風邪のとき", "頓服"])
    visit_date = st.date_input("受診日", value=date.today())
    days = st.number_input("日数（何日分）", min_value=1, max_value=365, value=14)
    times_per_day = st.selectbox("1日何回", [1, 2, 3], index=1)
    start_timing = st.selectbox("開始タイミング", ["朝から", "夕から"])
    submit = st.form_submit_button("追加")

    if submit:
        if not med.strip():
            st.warning("薬名が空だよ。入力してから追加してね")
        else:
            end_date = visit_date + timedelta(days=int(days) - 1)
            st.session_state.rows.append(
                {
                    "子ども": child,
                    "薬名": med.strip(),
                    "種類": category,
                    "受診日": str(visit_date),
                    "日数": int(days),
                    "1日回数": int(times_per_day),
                    "開始タイミング": start_timing,
                    "なくなる予定日": str(end_date),
                }
            )
            pd.DataFrame(st.session_state.rows).to_csv(CSV_PATH, index=False)
            st.success("追加！")


if st.session_state.rows:
    df = pd.DataFrame(st.session_state.rows)
    # 薬名が空の行を削除
    df = df[df["薬名"].astype(str).str.strip() != ""]

    # session_state と CSV にも反映
    st.session_state.rows = df.to_dict(orient="records")
    df.to_csv(CSV_PATH, index=False)

    # 完全に同じ行は1つにまとめる
    df = df.drop_duplicates()

    # session_state と CSV にも反映
    st.session_state.rows = df.to_dict(orient="records")
    df.to_csv(CSV_PATH, index=False)

    # 今日から何日残ってるか（マイナスもそのまま出す）
    today = date.today()
    df["残り日数(目安)"] = df["なくなる予定日"].apply(
        lambda s: (date.fromisoformat(s) - today).days
    )

    st.subheader("一覧")

    # 子ども別フィルター
    child_options = ["すべて"] + sorted(df["子ども"].unique().tolist())
    selected_child = st.selectbox("表示する子ども", child_options)

    if selected_child != "すべて":
        df_display = df[df["子ども"] == selected_child].copy()
    else:
        df_display = df.copy()

    # 期限切れを上に、その中で残り日数が少ない順
    df_display = df_display.sort_values("残り日数(目安)")

    # 表示用の状態列
    df_display["状態"] = df_display["残り日数(目安)"].apply(
        lambda x: "期限切れ" if x < 0 else f"残り{max(0, x)}日"
    )
    df_display["残り日数(目安)"] = df_display["残り日数(目安)"].clip(lower=0)


    # 表示する列を絞る
    df_display = df_display[
        ["子ども", "薬名", "種類", "受診日", "なくなる予定日", "残り日数(目安)", "状態"]
    ]

    # 色付け
    def highlight_status_row(row):
        days = row["残り日数(目安)"]

        if days < 0:
            return ["background-color: #f8d7da; color: #721c24; font-weight: bold;"] * len(row)
        elif days <= 3:
            return ["background-color: #fff3cd; color: #856404; font-weight: bold;"] * len(row)

        return [""] * len(row)

    styled_df = df_display.style.apply(highlight_status_row, axis=1)

    st.dataframe(
        styled_df,
        use_container_width=True,
        hide_index=True,
        height=350
    )

    st.subheader("削除")

    delete_options = [
        f"{row['子ども']} | {row['薬名']} | {row['受診日']}"
        for _, row in df.iterrows()
    ]

    if delete_options:
        selected_delete = st.selectbox("削除する薬を選ぶ", delete_options)

        if st.button("選んだ薬を削除"):
            child_name, med_name, visit_date_str = selected_delete.split(" | ")

            df = df[
                ~(
                    (df["子ども"] == child_name)
                    & (df["薬名"] == med_name)
                    & (df["受診日"] == visit_date_str)
                )
            ]

            st.session_state.rows = df.to_dict(orient="records")
            pd.DataFrame(st.session_state.rows).to_csv(CSV_PATH, index=False)

            st.success("削除したよ")
            st.rerun()