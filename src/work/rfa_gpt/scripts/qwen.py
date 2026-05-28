#!/usr/bin/env python
#
# RobotForAll www.robotforall.net
#
# Authors: Jeffrey Tan <i@jeffreytan.org>, Yong Cherng Liin (Leo)

import rospy
import rospkg
from std_msgs.msg import String, Bool
from subprocess import check_output

#1
from jupiterobot2_msgs.msg import YoloMsg

rospack = rospkg.RosPack()
pkg_path = rospack.get_path('rfa_gpt')
#2
current_visible_objects = "未检测到任何物品"

def get_cofig():
    input_topic = rospy.get_param('/rfa_gpt/INPUT_TOPIC')
    output_topic = rospy.get_param('/rfa_gpt/OUTPUT_TOPIC')
    return input_topic, output_topic
#3
def vision_callback(msg):
    global current_visible_objects
    detected_items = set() # 用 set 自动去重
    try:
        # 遍历画面里看到的所有物        
        for item in msg.yolo_object:             
            detected_items.add(item.name)
                    
        if len(detected_items) > 0:
            current_visible_objects = ", ".join(detected_items)       
        else:
            current_visible_objects = "未检测到任何物品"
    except Exception as e:
        pass

#initialize to get config
def init():
    rospy.init_node('rfa_gpt', anonymous=True)
    in_topic, out_topic = get_cofig()
    global pub 
    pub = rospy.Publisher(out_topic, String, queue_size=10)
    global tts_pub
    tts_pub = rospy.Publisher('/tts_output', String, queue_size=10)
    sub = rospy.Subscriber(in_topic, String, callback)
    rospy.Subscriber('/iat_text', String, callback)
    #4
    rospy.Subscriber('/yolo/object_info', YoloMsg, vision_callback)

#How to call rfa_gpt with msg
def ask_gpt(msg):
    result = check_output(['python3.8', pkg_path+ '/scripts/qwen_call.py', msg, pkg_path, current_visible_objects])
    return result

def callback(data):
    msg = data.data
    if msg != '' or msg != None:
        response = ask_gpt(msg)
        response_str = response.decode("utf-8")
        print(response_str)
        pub.publish(response_str)
        tts_pub.publish(response_str)

def main():
    init()
    rospy.spin() 
   
if __name__ == '__main__':
    try:
        main()
    except rospy.ROSInterruptException:
        pass
    