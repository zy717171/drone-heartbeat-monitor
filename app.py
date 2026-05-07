import streamlit as st
import time
import pandas as pd
import plotly.express as px
from datetime import datetime
import random

class HeartbeatSimulator:
    def __init__(self):
        self.send_sequence = 0
        self.receive_sequence = 0
        self.last_receive_time = None
        self.status = "正常"
        self.data_list = []
        self.consecutive_miss = 0
        self.max_miss = 3
        self.send_enabled = False
        self.packet_loss_rate = 0.0

    def send_heartbeat(self):
        self.send_sequence += 1
        current_time = datetime.now()
        timestamp = current_time.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        
        return {
            "序号": self.send_sequence,
            "发送时间": timestamp,
            "状态": "已发送"
        }

    def simulate_packet_loss(self):
        return random.random() < self.packet_loss_rate

    def receive_heartbeat(self, sent_data):
        current_time = datetime.now()
        timestamp = current_time.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        
        sent_time = datetime.strptime(sent_data["发送时间"], "%Y-%m-%d %H:%M:%S.%f")
        time_diff = (current_time - sent_time).total_seconds()
        
        if self.last_receive_time is not None:
            interval = (current_time - self.last_receive_time).total_seconds()
            if interval >= 1:
                self.consecutive_miss += 1
            else:
                self.consecutive_miss = 0
        
        self.last_receive_time = current_time
        self.receive_sequence = sent_data["序号"]
        
        if self.consecutive_miss >= self.max_miss:
            self.status = "超时"
        else:
            self.status = "正常"
        
        data = {
            "序号": sent_data["序号"],
            "发送时间": sent_data["发送时间"],
            "接收时间": timestamp,
            "延迟(ms)": int(time_diff * 1000),
            "状态": self.status,
            "连续丢失次数": self.consecutive_miss
        }
        
        self.data_list.append(data)
        
        if len(self.data_list) > 50:
            self.data_list = self.data_list[-50:]
        
        return data

def main():
    st.set_page_config(page_title="无人机心跳监控", layout="wide")
    st.title("无人机心跳自发自收模拟监控")
    
    if 'simulator' not in st.session_state:
        st.session_state.simulator = HeartbeatSimulator()
    
    if 'last_run' not in st.session_state:
        st.session_state.last_run = 0
    
    if 'rerun_trigger' not in st.session_state:
        st.session_state.rerun_trigger = 0
    
    col1, col2 = st.columns([1, 3])
    
    with col1:
        st.subheader("控制面板")
        
        if st.button("开始模拟"):
            st.session_state.simulator.send_enabled = True
            st.session_state.last_run = time.time()
        
        if st.button("停止模拟"):
            st.session_state.simulator.send_enabled = False
        
        if st.button("重置数据"):
            st.session_state.simulator = HeartbeatSimulator()
            st.session_state.last_run = 0
        
        st.subheader("丢包率设置")
        loss_rate = st.slider("模拟丢包率", 0.0, 0.5, 0.0, 0.05)
        st.session_state.simulator.packet_loss_rate = loss_rate
        
        st.subheader("当前状态")
        if st.session_state.simulator.data_list:
            latest = st.session_state.simulator.data_list[-1]
            st.metric("最新序号", latest["序号"])
            st.metric("最新发送时间", latest["发送时间"])
            st.metric("最新接收时间", latest["接收时间"])
            status_color = "#00ff00" if latest["状态"] == "正常" else "#ff0000"
            st.markdown(f"<p style='color:{status_color};font-size:20px;font-weight:bold;'>状态: {latest['状态']}</p>", unsafe_allow_html=True)
            st.metric("延迟(ms)", latest["延迟(ms)"])
            st.metric("连续丢失次数", latest["连续丢失次数"])
    
    with col2:
        st.subheader("心跳序号趋势图")
        df = pd.DataFrame(st.session_state.simulator.data_list)
        fig = px.line(
            df,
            x='接收时间', 
            y='序号',
            title='心跳序号变化趋势',
            labels={'序号': '心跳序号', '接收时间': '时间'},
            line_color='blue',
            markers=True
        )
        fig.update_layout(
            xaxis_title='时间',
            yaxis_title='心跳序号',
            height=400,
            xaxis_tickangle=-45
        )
        st.plotly_chart(fig, use_container_width=True)
        
        st.subheader("心跳数据列表")
        if not df.empty:
            st.dataframe(df[["序号", "发送时间", "接收时间", "延迟(ms)", "状态"]], use_container_width=True)
    
    if st.session_state.simulator.send_enabled:
        current_time = time.time()
        if current_time - st.session_state.last_run >= 1:
            sent_data = st.session_state.simulator.send_heartbeat()
            
            if not st.session_state.simulator.simulate_packet_loss():
                st.session_state.simulator.receive_heartbeat(sent_data)
            else:
                if st.session_state.simulator.last_receive_time is not None:
                    interval = (datetime.now() - st.session_state.simulator.last_receive_time).total_seconds()
                    if interval >= 1:
                        st.session_state.simulator.consecutive_miss += 1
                
                if st.session_state.simulator.consecutive_miss >= st.session_state.simulator.max_miss:
                    st.session_state.simulator.status = "超时"
                else:
                    st.session_state.simulator.status = "正常"
                
                data = {
                    "序号": sent_data["序号"],
                    "发送时间": sent_data["发送时间"],
                    "接收时间": "丢失",
                    "延迟(ms)": -1,
                    "状态": st.session_state.simulator.status,
                    "连续丢失次数": st.session_state.simulator.consecutive_miss
                }
                st.session_state.simulator.data_list.append(data)
                if len(st.session_state.simulator.data_list) > 50:
                    st.session_state.simulator.data_list = st.session_state.simulator.data_list[-50:]
            
            st.session_state.last_run = current_time
            st.session_state.rerun_trigger += 1
            
            if st.session_state.simulator.status == "超时":
                st.error("⚠️ 连接超时警告：连续3秒未收到心跳包！")
        
        time.sleep(0.1)
        st.rerun()

if __name__ == "__main__":
    main()
