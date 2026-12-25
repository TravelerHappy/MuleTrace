import streamlit as st

st.title("MuleTrace")
st.write("ระบบช่วยตรวจจับบัญชีม้าและการฟอกเงิน")

st.sidebar.write("Menu")

left, right = st.columns(2)
left.write("Left Column")
right.write("Right Column")

tab1, tab2 = st.tabs(["Tab 1", "Tab 2"])
with tab1:
    st.write("This is tab 1")
with tab2:
    st.write("This is tab 2")