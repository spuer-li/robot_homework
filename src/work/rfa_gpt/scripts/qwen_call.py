#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
import yaml
import json
from datetime import datetime
from openai import OpenAI

def process_chat():
    # ==========================================
    # 1. 接收从 qwen.py 传过来的参数
    # ==========================================
    if len(sys.argv) < 3:
        print("Error: 缺少参数。")
        return
        
    user_msg = sys.argv[1]
    pkg_path = sys.argv[2]
    
    # 新增：接收第 3 个参数（视觉数据），如果没传则默认没看到东西
    vision_data = sys.argv[3] if len(sys.argv) > 3 else "未检测到任何物品"
    
    config_file = os.path.join(pkg_path, 'config', 'qwen.yaml')
    history_file = os.path.join(pkg_path, 'history.json') 

    # ==========================================
    # 2. 读取 YAML 配置文件
    # ==========================================
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            v = yaml.load(f, Loader=yaml.SafeLoader)
    except Exception as e:
        print(f"配置文件读取失败: {e}")
        return

    client = OpenAI(
        api_key=v['OPENAI_API_KEY'],
        base_url=v['BASE_URL']
    )
    set_model = v['MODEL']
    
    # ==========================================
    # 3. 组装终极 System Prompt (融合时间、地点、视觉、人设)
    # ==========================================
    now = datetime.now()
    current_time = now.strftime('%I:%M %p')
    current_pose = "Auditorium (礼堂)"

    full_content = f"""
    {v.get('TITLE', '售货机器人')}
    当前时间是 {current_time}，你的位置是 {current_pose}。
    
    【重要视觉情报】：当前你的摄像头（YOLOv5）看到了顾客面前有：{vision_data}。
    如果顾客问“这个多少钱”、“我手里拿的是什么”，请务必结合你看到的物品英文名，直接用中文回答！
    
    {v.get('PROMPT', '')}
    
    当前商品信息：
    {v.get('INFO', '')}
    """
    system_prompt = {"role": "system", "content": full_content}

    # ==========================================
    # 4. 读取 history.json 恢复记忆
    # ==========================================
    history = []
    if os.path.exists(history_file):
        try:
            with open(history_file, 'r', encoding='utf-8') as f:
                history = json.load(f)
        except Exception:
            history = []

    # 记忆长度控制（保留最近 3 轮问答），防止 Token 超限
    if len(history) > 6:
        history = history[-6:]

    # ==========================================
    # 5. 退出指令（清空记忆机制）
    # ==========================================
    if any(word in user_msg for word in ["再见", "不需要了", "退下", "拜拜"]):
        if os.path.exists(history_file):
            os.remove(history_file) # 删掉本地记忆文件
        print("期待您的下次光临，祝您有个愉快的夜晚！") 
        return # 直接退出，不调用大模型

    # ==========================================
    # 6. 调用大模型 API
    # ==========================================
    messages = [system_prompt] + history + [{"role": "user", "content": user_msg}]
    
    try:
        response = client.chat.completions.create(
            model=set_model,
            messages=messages,
            temperature=0.7
        )
        reply_text = response.choices[0].message.content
        
    except Exception as e:
        print("抱歉，网络好像有点卡，您可以再说一遍吗？")
        return

    # ==========================================
    # 7. 保存本次对话，并输出结果给父进程
    # ==========================================
    history.append({"role": "user", "content": user_msg})
    history.append({"role": "assistant", "content": reply_text})
    
    with open(history_file, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2) 

    # 这里的 print 会被 qwen.py 的 check_output 截获，并最终交给 TTS 播报
    print(reply_text)

if __name__ == '__main__':
    process_chat()