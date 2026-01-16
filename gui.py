import keyboard
import sys
import json
import shutil
import uuid
import os
from PyQt5.QtWidgets import QApplication, QMainWindow, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QLabel, QPushButton, QLineEdit, QInputDialog, QFileDialog, QMessageBox, QHBoxLayout
from PyQt5.QtCore import Qt
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyQt5.QtCore import QUrl, QEvent
from PyQt5.QtGui import QKeySequence, QColor
import pyaudio
import numpy as np
from pydub import AudioSegment

# JSON 文件路径
DB_PATH = 'data.json'
AUDIO_FOLDER = 'audios'

# 确保音频文件夹存在
if not os.path.exists(AUDIO_FOLDER):
    os.makedirs(AUDIO_FOLDER)

# 初始 JSON 数据结构


def load_data():
    if os.path.exists(DB_PATH):
        with open(DB_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def save_data(data):
    with open(DB_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle('csgo语音包')
        self.setGeometry(100, 100, 800, 600)

        self.data = load_data()  # 加载 JSON 数据
        self.player = QMediaPlayer()  # 创建音频播放器实例
        self.current_playing = None  # 当前播放的音频文件
        self.current_row = 0

        # 监听播放器状态变化，更新按钮文本
        self.player.stateChanged.connect(self.update_play_button)

        self.initUI()

    def initUI(self):
        # 主布局
        main_layout = QVBoxLayout()

        # 文件上传按钮
        self.upload_button = QPushButton('上传音频文件', self)
        self.upload_button.clicked.connect(self.upload_audio)
        main_layout.addWidget(self.upload_button)

        # 表格
        self.table_widget = QTableWidget(self)
        self.table_widget.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table_widget.setColumnCount(3)  # 去掉idx，减少一列
        self.table_widget.setHorizontalHeaderLabels(['标题', '路径', '操作'])
        self.table_widget.setRowCount(len(self.data))  # 表格行数

        self.table_widget.setColumnWidth(0, 250)  # 设置标题列宽度
        self.table_widget.setColumnWidth(1, 250)  # 设置路径列宽度
        self.table_widget.setColumnWidth(2, 200)  # 设置操作列宽度

        self.populate_table()

        main_layout.addWidget(self.table_widget)

        # 创建一个窗口容器
        container = QWidget()
        container.setLayout(main_layout)

        self.setCentralWidget(container)

    def populate_table(self):
        """填充表格数据"""
        self.table_widget.setRowCount(len(self.data))
        for row, entry in enumerate(self.data):
            self.table_widget.setItem(row, 0, QTableWidgetItem(entry['title']))
            self.table_widget.setItem(row, 1, QTableWidgetItem(entry['path']))

            # 创建操作按钮
            operation_layout = QHBoxLayout()

            # 设置内边距和间距
            operation_layout.setContentsMargins(
                10, 10, 10, 10)  # 设置布局的外边距（padding）
            operation_layout.setSpacing(15)  # 设置控件之间的间距

            # 删除按钮
            delete_button = QPushButton('删除', self)
            delete_button.clicked.connect(
                lambda _, row=row: self.delete_row(row))
            operation_layout.addWidget(delete_button)

            # 播放/暂停按钮
            play_button = QPushButton('播放', self)
            play_button.clicked.connect(
                lambda _, row=row: self.toggle_play_pause(row, play_button))
            operation_layout.addWidget(play_button)

            # 创建一个 QWidget 用于承载操作按钮
            operation_widget = QWidget(self)
            operation_widget.setLayout(operation_layout)

            # 将操作按钮添加到表格的操作列
            self.table_widget.setCellWidget(row, 2, operation_widget)

            # 设置表格的行高
            self.table_widget.setRowHeight(row, 60)  # 设置每一行的高度为 60px

    def upload_audio(self):
        """上传音频文件并重命名为唯一ID"""
        # 打开文件选择对话框
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择音频文件", "", "Audio Files (*.wav *.mp3 *.flac)")
        if file_path:
            # 获取用户输入的音频标题
            title, ok = QInputDialog.getText(self, '输入标题', '请输入音频标题:')
            if ok and title:
                # 生成一个唯一的 UUID 作为文件名
                unique_id = str(uuid.uuid4())  # 生成唯一ID
                file_extension = os.path.splitext(file_path)[1]  # 获取文件扩展名
                new_filename = unique_id + file_extension  # 使用UUID作为文件名

                # 创建目标路径
                new_path = os.path.join(AUDIO_FOLDER, new_filename)

                # 复制文件到目标目录，并重命名为唯一ID
                shutil.copy(file_path, new_path)

                # 将数据添加到表格数据中
                new_entry = {
                    "title": title,
                    "path": new_path
                }
                self.data.append(new_entry)

                # 更新表格
                self.populate_table()

                # 更新 JSON 数据
                save_data(self.data)
                global audios
                audios = load_data()

    def delete_row(self, row):
        """删除选中的表格行"""
        reply = QMessageBox.question(
            self, '删除', '确定要删除此项吗?', QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.data.pop(row)

            # 删除文件
            file_path = self.table_widget.item(row, 1).text()
            if os.path.exists(file_path):
                os.remove(file_path)

            # 更新表格和 JSON 数据
            self.populate_table()
            save_data(self.data)
            global audios
            audios = load_data()

    def play_audio(self, row):
        """播放选中的音频"""
        file_path = self.table_widget.item(row, 1).text()
        url = QUrl.fromLocalFile(file_path)
        media_content = QMediaContent(url)
        self.player.setMedia(media_content)
        self.player.play()
        self.current_playing = row

    def toggle_play_pause(self, row, play_button):
        """切换播放/暂停"""
        if self.current_playing == row and self.player.state() == QMediaPlayer.PlayingState:
            self.player.pause()  # 如果正在播放，点击则暂停
            play_button.setText('播放')  # 更新按钮文本为 播放
        else:
            self.play_audio(row)  # 如果没有播放，开始播放
            play_button.setText('暂停')  # 更新按钮文本为 暂停

    def update_play_button(self, state):
        """根据播放器状态更新播放按钮文本"""
        for row in range(self.table_widget.rowCount()):
            play_button = self.table_widget.cellWidget(
                row, 2).layout().itemAt(1).widget()
            if self.player.state() == QMediaPlayer.PlayingState:
                play_button.setText('暂停')
            else:
                play_button.setText('播放')

    def select_row(self, row=0):
        self.table_widget.selectRow(row)

    def highlight_only_one_row(self, row):
        for r in range(self.table_widget.rowCount()):
            for c in range(self.table_widget.columnCount()):
                item = self.table_widget.item(r, c)
                if item:
                    item.setBackground(
                        QColor("#d0ebff") if r == row else QColor("white")
                    )


# ================= 配置区 =================
REAL_MIC_NAME = "External Mic"      # 物理麦克风索引
VIRTUAL_MIC_NAME = "CABLE Input"   # 虚拟音频线 (CABLE Input) 索引
CHUNK = 1024
RATE = 48000
# ==========================================


class AudioEngine:
    def __init__(self):
        self.p = pyaudio.PyAudio()
        self.mode = "MIC"
        self.is_running = True
        self.file_raw_data = np.array([], dtype=np.int16)

        # 1. 预加载音频文件

        self.file_ptr = 0

        input_device_index = self.find_device_index(
            REAL_MIC_NAME, is_input=True)
        output_device_index = self.find_device_index(
            VIRTUAL_MIC_NAME, is_input=False)

        # 2. 开启输出流（目标：虚拟麦克风）
        # 我们使用回调模式来驱动输出
        self.out_stream = self.p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=RATE,
            output=True,
            output_device_index=output_device_index,
            frames_per_buffer=CHUNK,
            stream_callback=self.callback
        )
        self.out_stream.stop_stream()

        # 3. 开启输入流（源：物理麦克风）
        # 物理麦克风建议使用阻塞式读取，以便更稳定地获取原始数据
        self.in_stream = self.p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=RATE,
            input=True,
            input_device_index=input_device_index,
            frames_per_buffer=CHUNK
        )

    def set_current_audio(self, raw_data):
        if raw_data is None:
            self.file_raw_data = np.array([], dtype=np.int16)
            self.file_ptr = 0
            return
        try:
            self.file_raw_data = np.frombuffer(raw_data, dtype=np.int16)
            print(f"音频文件加载成功")
        except Exception as e:
            print(f"音频文件加载失败: {e}")
            self.file_raw_data = np.array([], dtype=np.int16)
        self.file_ptr = 0

    def callback(self, _1, frame_count, _2, status):
        if self.mode == "MIC":
            # 从物理麦克风实时读取数据
            try:
                # exception_on_overflow=False 防止由于读取不及时导致的崩溃
                mic_data = self.in_stream.read(
                    frame_count, exception_on_overflow=False)
                mic_np = np.frombuffer(mic_data, dtype=np.int16)
                start = self.file_ptr
                end = start + frame_count
                if end > len(self.file_raw_data):
                    data_chunk = self.file_raw_data[start:]
                    self.file_ptr = 0
                    padding = frame_count - len(data_chunk)
                    data_chunk = np.concatenate(
                        (data_chunk, self.file_raw_data[:padding]))
                else:
                    data_chunk = self.file_raw_data[start:end]
                    self.file_ptr = end
                mixed = None
                if self.file_raw_data.size == 0:
                    mixed = mic_np.astype(np.int32)
                else:
                    mixed = mic_np.astype(np.int32) + \
                        data_chunk.astype(np.int32)
                mixed = np.clip(mixed, -32768, 32767).astype(np.int16)
                return (mixed, pyaudio.paContinue)
            except Exception as e:
                print(e)
                # 如果读取失败，返回静音数据，防止爆音
                return (b'\x00' * frame_count * 2, pyaudio.paContinue)
        elif self.mode == "FILE":
            start = self.file_ptr
            end = start + frame_count
            if end > len(self.file_raw_data):
                data_chunk = self.file_raw_data[start:]
                self.file_ptr = 0
                padding = frame_count - len(data_chunk)
                data_chunk = np.concatenate(
                    (data_chunk, self.file_raw_data[:padding]))
            else:
                data_chunk = self.file_raw_data[start:end]
                self.file_ptr = end
            return (data_chunk.tobytes(), pyaudio.paContinue)

    def find_device_index(self, keyword, is_input=True):
        """根据关键词寻找设备索引"""
        for i in range(self.p.get_device_count()):
            info = self.p.get_device_info_by_index(i)
            name = info.get('name')
            # 检查是否符合输入/输出角色并匹配名称
            channels = info.get('maxInputChannels') if is_input else info.get(
                'maxOutputChannels')
            if channels > 0 and keyword.lower() in name.lower():
                role = "输入" if is_input else "输出"
                print(f"📍 匹配到{role}设备: {name} (Index: {i})")
                return i
        return None

    def toggle(self):
        self.mode = "FILE" if self.mode == "MIC" else "MIC"
        print(f"\n[切换] 当前模式: {'文件播放' if self.mode == 'FILE' else '真人麦克风'}")

    def start(self):
        self.out_stream.start_stream()
        # try:
        #     while self.is_running:
        #         import time
        #         time.sleep(0.1)c
        # except KeyboardInterrupt:
        #     self.cleanup()

    def stop(self):
        self.out_stream.stop_stream()

    def cleanup(self):
        self.is_running = False
        self.out_stream.stop_stream()
        self.out_stream.close()
        self.in_stream.stop_stream()
        self.in_stream.close()
        self.p.terminate()


engine = AudioEngine()
window = None
audios = load_data()
load_audios = []
for item in audios:
    audio = AudioSegment.from_file(
        item['path']).set_channels(1).set_frame_rate(RATE)
    load_audios.append(audio)
if len(load_audios) > 0:
    engine.set_current_audio(load_audios[0].raw_data)
cur_audio_idx = 0
is_playing = False
key_map = {
    'f1': 0, 'f2': 1, 'f3': 2, 'f4': 3, 'f5': 4,
    'f6': 5, 'f7': 6, 'f8': 7, 'f9': 8, 'f10': 9
}


def on_press(event):
    try:
        global is_playing, key_map, window, load_audios
        if event.event_type == keyboard.KEY_UP:
            key_name = event.name
            global cur_audio_idx
            if key_name in key_map:
                cur_audio_idx = key_map[key_name]
                print(
                    f"切换音乐 {audios[cur_audio_idx]['title']}")
                if len(load_audios) > cur_audio_idx:
                    engine.set_current_audio(
                        load_audios[cur_audio_idx].raw_data)
            elif key_name == 'c' and is_playing is True:
                is_playing = False
                engine.stop()
            elif key_name == 'f12':
                engine.set_current_audio(None)

        if event.event_type == keyboard.KEY_DOWN:
            key_name = event.name
            if key_name == 'c' and is_playing is False:
                is_playing = True
                engine.start()
            # if key_name == 'c':
            #     engine.set_current_audio(None)
    except Exception as e:
        print(e)


def main():
    # engine.start()
    keyboard.hook(on_press)
    global window
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
