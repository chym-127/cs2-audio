import sounddevice as sd

# 设置采样率和通道
SAMPLE_RATE = 48000  # 采样率：44.1kHz
CHANNELS = 1  # 单声道（如果你的麦克风是立体声，可以设置为 2）
BLOCK_SIZE = 1024  # 每次处理的音频块大小

# 创建一个回调函数，实时获取麦克风输入并播放


def callback(indata, outdata, frames, time, status):
    if status:
        print(status)
    # 将从麦克风录得的音频数据写到扬声器
    outdata[:] = indata


# 打开音频流，使用回调函数
with sd.Stream(samplerate=SAMPLE_RATE, channels=CHANNELS, callback=callback):
    print("开始播放麦克风声音，按 Ctrl+C 停止...")
    try:
        # 运行无限循环，等待用户按下 Ctrl+C 停止
        while True:
            pass
    except KeyboardInterrupt:
        print("\n停止播放麦克风声音")
