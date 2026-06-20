import streamlit as st
import pandas as pd
import pymysql
import plotly.express as px
from datetime import date

# ================= 配置区域 =================
DB_USER = "chuan1"
DB_PASSWORD = "FTi2ISyFwRnenlvd"  # <--- 确保密码正确
DB_HOST = "mysql7.sqlpub.com"
DB_PORT = 3312
DB_NAME = "student_system_pro"

# 设置页面配置
st.set_page_config(page_title="高校学生信息管理系统", page_icon="🎓", layout="wide")

# 自定义 CSS (美化界面)
st.markdown("""
<style>
    .main-header {font-size: 2.5rem; color: #1f77b4; font-weight: bold;}
    .metric-card {background-color: #ffffff; padding: 20px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); text-align: center;}
    .stButton>button {border-radius: 20px; font-weight: bold;}
    div[data-testid="stMetric"] {background-color: #f0f2f6; padding: 15px; border-radius: 10px;}
</style>
""", unsafe_allow_html=True)

# ================= 数据库工具函数 =================
def get_connection():
    try:
        return pymysql.connect(host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD, database=DB_NAME, charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor)
    except Exception as e:
        st.error(f"数据库连接失败: {e}")
        return None

def run_query(query, params=None):
    conn = get_connection()
    if not conn: return pd.DataFrame()
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
            conn.commit()
            if query.strip().upper().startswith("SELECT"):
                return pd.DataFrame(cursor.fetchall())
            return True
    except Exception as e:
        st.error(f"SQL执行错误: {e}")
        return False
    finally:
        conn.close()

# ================= 侧边栏导航 =================
st.sidebar.title("功能菜单")
menu = st.sidebar.radio("请选择功能模块", ["系统驾驶舱", "学生管理", "教师管理", "成绩录入与分析"])

# ================= 1. 系统驾驶舱 =================
if menu == "系统驾驶舱":
    st.markdown('<div class="main-header">📊 系统数据驾驶舱</div>', unsafe_allow_html=True)

    # 获取统计数据
    df_students = run_query("SELECT * FROM students")
    df_teachers = run_query("SELECT * FROM teachers")
    df_scores = run_query("SELECT * FROM scores")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="👨‍🎓 学生总数", value=len(df_students))
    with col2:
        st.metric(label="👩‍🏫 教师总数", value=len(df_teachers))
    with col3:
        st.metric(label="📝 成绩记录数", value=len(df_scores))
    with col4:
        avg_score = df_scores['score'].mean() if len(df_scores) > 0 else 0
        st.metric(label="📈 平均分", value=f"{avg_score:.1f}")

    st.divider()

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("🍰 班级人数分布 (饼状图)")
        if not df_students.empty:
            class_counts = df_students['class_name'].value_counts()
            fig_pie = px.pie(values=class_counts.values, names=class_counts.index, hole=0.4)
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("暂无学生数据")

    with c2:
        st.subheader("📉 成绩趋势分析 (折线图)")
        if not df_scores.empty:
            # 简单的按日期聚合
            score_trend = df_scores.groupby('exam_date')['score'].mean().reset_index()
            fig_line = px.line(score_trend, x='exam_date', y='score', markers=True)
            st.plotly_chart(fig_line, use_container_width=True)
        else:
            st.info("暂无成绩数据")

# ================= 2. 学生管理 (核心修复部分) =================
elif menu == "学生管理":
    st.markdown('<div class="main-header">🎓 学生信息管理</div>', unsafe_allow_html=True)

    # 定义刷新函数
    def refresh_student_data():
        return run_query("SELECT * FROM students ORDER BY id")

    # 初始化 Session State 用于缓存数据，避免每次操作都闪烁
    if 'df_students' not in st.session_state:
        st.session_state.df_students = refresh_student_data()

    # 顶部统计卡片
    df = st.session_state.df_students
    c1, c2, c3 = st.columns(3)
    with c1: st.metric("当前在册", f"{len(df)} 人")
    with c2:
        avg_age = df['age'].mean() if not df.empty else 0
        st.metric("平均年龄", f"{avg_age:.1f} 岁")
    with c3:
        male_ratio = (df['gender'] == '男').sum() / len(df) * 100 if not df.empty else 0
        st.metric("男生比例", f"{male_ratio:.0f}%")

    st.divider()

    # 搜索与刷新栏
    col_search, col_refresh = st.columns([4, 1])
    with col_search:
        search_term = st.text_input("输入姓名或班级进行搜索", placeholder="例如：张三 或 计算机一班")
    with col_refresh:
        # 刷新按钮
        if st.button("🔄 刷新数据", type="primary"):
            st.session_state.df_students = refresh_student_data()
            st.rerun()

    # 过滤显示
    display_df = df
    if search_term:
        display_df = df[df['name'].str.contains(search_term) | df['class_name'].str.contains(search_term)]

    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.divider()

    # 操作区：添加与删除
    tab1, tab2 = st.tabs(["➕ 录入新生", "🗑️ 删除学生"])

    with tab1:
        with st.form("add_student_form"):
            c1, c2 = st.columns(2)
            new_name = c1.text_input("姓名")
            new_gender = c2.selectbox("性别", ["男", "女"])
            c3, c4 = st.columns(2)
            new_class = c3.text_input("班级名称")
            new_age = c4.number_input("年龄", min_value=15, max_value=30, value=20)

            submitted = st.form_submit_button("确认添加")
            if submitted:
                if new_name and new_class:
                    sql = "INSERT INTO students (name, gender, class_name, age) VALUES (%s, %s, %s, %s)"
                    res = run_query(sql, (new_name, new_gender, new_class, new_age))
                    if res is True:
                        st.success(f"✅ 学生 {new_name} 添加成功！")
                        st.session_state.df_students = refresh_student_data() # 立即更新内存数据
                        st.rerun() # 自动刷新页面
                else:
                    st.warning("请填写完整信息")

    with tab2:
        del_id = st.number_input("输入要删除的学生ID", min_value=1, step=1)
        if st.button("⚠️ 删除该学生", type="secondary"):
            # 【核心修复】级联删除逻辑
            try:
                conn = get_connection()
                if conn:
                    with conn.cursor() as cursor:
                        # 1. 先删除该学生的所有成绩
                        cursor.execute("DELETE FROM scores WHERE student_id = %s", (del_id,))
                        # 2. 再删除学生本人
                        cursor.execute("DELETE FROM students WHERE id = %s", (del_id,))

                        if cursor.rowcount > 0:
                            conn.commit()
                            st.success(f"✅ ID为 {del_id} 的学生及其成绩已彻底删除！")
                            st.session_state.df_students = refresh_student_data() # 立即更新
                            st.rerun()
                        else:
                            st.error(f"❌ 未找到 ID 为 {del_id} 的学生。")
                    conn.close()
            except Exception as e:
                st.error(f"删除出错: {e}")

# ================= 3. 教师管理 =================
elif menu == "教师管理":
    st.markdown('<div class="main-header">👩‍🏫 教师资源管理</div>', unsafe_allow_html=True)

    if 'df_teachers' not in st.session_state:
        st.session_state.df_teachers = run_query("SELECT * FROM teachers")

    df_t = st.session_state.df_teachers
    st.dataframe(df_t, use_container_width=True, hide_index=True)

    with st.expander("添加新教师"):
        with st.form("add_teacher_form"):
            t_name = st.text_input("教师姓名")
            t_sub = st.text_input("教授科目")
            t_phone = st.text_input("联系电话")
            if st.form_submit_button("添加教师"):
                if t_name:
                    sql = "INSERT INTO teachers (name, subject, phone) VALUES (%s, %s, %s)"
                    if run_query(sql, (t_name, t_sub, t_phone)):
                        st.success("添加成功")
                        st.session_state.df_teachers = run_query("SELECT * FROM teachers")
                        st.rerun()

# ================= 4. 成绩录入与分析 =================
elif menu == "成绩录入与分析":
    st.markdown('<div class="main-header">📝 成绩录入与分析</div>', unsafe_allow_html=True)

    # 使用 JOIN 查询，彻底解决关联问题
    sql_detail = """
        SELECT s.id as record_id, st.name as student_name, t.name as teacher_name,
               s.score, s.exam_date
        FROM scores s
        JOIN students st ON s.student_id = st.id
        JOIN teachers t ON s.teacher_id = t.id
        ORDER BY s.exam_date DESC
    """
    df_scores = run_query(sql_detail)

    if df_scores is not None and not df_scores.empty:
        st.dataframe(df_scores, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("📊 成绩可视化分析")
        c1, c2 = st.columns(2)

        with c1:
            st.caption("各科平均分对比")
            fig_bar = px.bar(df_scores, x='teacher_name', y='score', color='teacher_name', title="教师所教课程平均分")
            st.plotly_chart(fig_bar, use_container_width=True)

        with c2:
            st.caption("分数段分布")
            df_scores['level'] = pd.cut(df_scores['score'], bins=[0, 60, 70, 80, 90, 100], labels=['不及格', '及格', '中等', '良好', '优秀'])
            fig_hist = px.histogram(df_scores, x='level', title="成绩等级分布")
            st.plotly_chart(fig_hist, use_container_width=True)
    else:
        st.info("暂无成绩数据，请先录入。")

    st.divider()
    st.subheader("➕ 录入新成绩")
    # 获取下拉选项
    students_list = run_query("SELECT id, name FROM students")
    teachers_list = run_query("SELECT id, name FROM teachers")

    if not students_list.empty and not teachers_list.empty:
        with st.form("add_score_form"):
            col_a, col_b = st.columns(2)
            sel_stu = col_a.selectbox("选择学生", students_list['name'], index=0)
            sel_tea = col_b.selectbox("选择教师", teachers_list['name'], index=0)

            # 获取对应的 ID
            stu_id = students_list[students_list['name'] == sel_stu]['id'].values[0]
            tea_id = teachers_list[teachers_list['name'] == sel_tea]['id'].values[0]

            col_c, col_d = st.columns(2)
            new_score = col_c.number_input("分数", 0.0, 100.0, 80.0)
            new_date = col_d.date_input("考试日期", date.today())

            if st.form_submit_button("保存成绩"):
                sql = "INSERT INTO scores (student_id, teacher_id, score, exam_date) VALUES (%s, %s, %s, %s)"
                if run_query(sql, (int(stu_id), int(tea_id), float(new_score), new_date)):
                    st.success("成绩录入成功！")
                    st.rerun()
    else:
        st.warning("请先添加学生和教师数据才能录入成绩。")