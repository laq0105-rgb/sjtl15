import streamlit as st
import math

# 1. 页面配置
st.set_page_config(page_title="矿热炉参数自由互推系统", layout="wide")

# 2. 界面样式
st.markdown("""
    <style>
    .main { background-color: #f8fafc; }
    div[data-testid="stMetricContainer"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        padding: 15px;
        border-radius: 10px;
    }
    </style>
    """, unsafe_allow_html=True)

st.markdown("<h2 style='text-align: center;'>⚖️ 矿热炉补偿参数全自由互推系统</h2>", unsafe_allow_html=True)
st.divider()

# 3. 初始化会话状态 (设定默认值)
if 's_rated' not in st.session_state:
    st.session_state.s_rated = 45000.0   # 额定容量
    st.session_state.overload = 20.0    # 超负荷
    st.session_state.p_active = 47520.0  # 有功功率
    st.session_state.u_sys_common = 310.0 # 常用电压
    st.session_state.u_sys_max = 330.0    # 最高电压
    st.session_state.cos_phi1 = 0.55     # 自然因数
    st.session_state.cos_phi2 = 0.85     # 目标因数

# 4. 联动推演函数
def sync_params(key):
    # 当修改容量或超负荷时，推算有功功率: P = S * (1 + overload%) * 0.88
    if key in ['s_rated', 'overload']:
        st.session_state.p_active = st.session_state.s_rated * (1 + st.session_state.overload/100) * 0.88
    # 当修改有功功率时，反向推算超负荷百分比
    elif key == 'p_active':
        st.session_state.overload = (st.session_state.p_active / (st.session_state.s_rated * 0.88) - 1) * 100

# 5. 参数输入区
with st.container():
    col1, col2 = st.columns(2)
    with col1:
        st.number_input("电炉变额定容量 (kVA)", key="s_rated", on_change=sync_params, args=('s_rated',))
        st.number_input("长期超负荷 (%)", key="overload", on_change=sync_params, args=('overload',))
        st.number_input("有功功率 (kW)", key="p_active", on_change=sync_params, args=('p_active',))
        st.number_input("高压侧电压 (kV)", value=110.0)
        
    with col2:
        st.number_input("二次常用电压 (V)", key="u_sys_common")
        st.number_input("二次最高电压 (V)", key="u_sys_max")
        st.slider("自然功率因数 cosφ1", 0.40, 0.90, key="cos_phi1")
        st.slider("目标功率因数 cosφ2", 0.80, 0.98, key="cos_phi2")

# 6. 后台自动推演硬件规格 (基于百特方案标准)
p_rate = 0.01 
# 根据最高电压自动选择电容器电压等级
if st.session_state.u_sys_max <= 315:
    u_cap_n, q_unit = 380, 84.0
elif st.session_state.u_sys_max <= 335:
    u_cap_n, q_unit = 400, 90.0
else:
    u_cap_n, q_unit = 480, 100.0

# 容量演算
tan_diff = math.tan(math.acos(st.session_state.cos_phi1)) - math.tan(math.acos(st.session_state.cos_phi2))
q_eff = st.session_state.p_active * tan_diff
q_inst = q_eff * (1 - p_rate) * (u_cap_n**2 / st.session_state.u_sys_common**2)

# 硬件分布推演
q_step = q_unit * 6 
steps_phase = math.ceil((q_inst/3) / q_step)
cabinets_phase = math.ceil(steps_phase / 6)
i_step = q_step / (math.sqrt(3) * st.session_state.u_sys_common / 1000)
load_ratio = (i_step / 1800.0) * 100

# 7. 结果展示
st.divider()
st.subheader("💡 推演结论与硬件清单")
c1, c2, c3 = st.columns(3)
c1.metric("演算有效容量", f"{q_eff:.0f} kVar")
c2.metric("演算安装容量", f"{q_inst:.0f} kVar")
c3.metric("匹配电容器电压", f"{u_cap_n} V")

res_l, res_r = st.columns(2)
with res_l:
    st.info(f"""
    **物理配置 (每相)**:
    * 建议柜数: {cabinets_phase} 台/相
    * 投切路数: {steps_phase} 路/相
    * 单路容量: {q_step:.0f} kVar
    """)
with res_r:
    status = "✅" if load_ratio < 70 else "⚠️"
    st.info(f"""
    **安全核算**:
    * 支路运行电流: {i_step:.2f} A
    * 接触器负载率: {load_ratio:.1f}% {status}
    * 变压器出力率: {(st.session_state.p_active / st.session_state.s_rated)*100:.1f}%
    """)
