import sys
import os
import json
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QCalendarWidget,
    QVBoxLayout, QWidget, QLabel, QHBoxLayout, QStatusBar, QLineEdit, QScrollArea, QFrame
)
from PyQt6.QtCore import QDate, QLocale, Qt
from PyQt6.QtGui import QColor, QBrush, QPainter
from lunar_python import Solar

CHINESE_MONTH = ["正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二"]
CHINESE_DAY = [
    "初一", "初二", "初三", "初四", "初五", "初六", "初七", "初八", "初九", "初十",
    "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
    "廿一", "廿二", "廿三", "廿四", "廿五", "廿六", "廿七", "廿八", "廿九", "三十"
]
LUNAR_FESTIVALS = {
    (1, 1): "春节",
    (1, 15): "元宵节",
    (5, 5): "端午节",
    (8, 15): "中秋节"
}
SOLAR_FESTIVALS = {
    (1, 1): "元旦",
    (5, 1): "劳动节",
    (10, 1): "国庆节"
}
EVENT_FILE = "event_data.json"

class FestivalCalendarWidget(QCalendarWidget):
    def __init__(self, parent=None, events=None):
        super().__init__(parent)
        self.events = events if events is not None else {}
        # 优化：扩大月份年份栏宽度和字体
        self.setStyleSheet("""
            QCalendarWidget QToolButton {
                min-width: 160px; /* 默认80，扩大100% */
                font-size: 18px;  /* 默认12，扩大50% */
                height: 32px;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                min-height: 40px;
            }
        """)

    def get_text_color(self):
        # 检测背景色亮度，决定字体颜色
        palette = self.palette()
        bg_color = palette.color(self.backgroundRole())
        # 亮度公式：0.299*R + 0.587*G + 0.114*B
        brightness = 0.299 * bg_color.red() + 0.587 * bg_color.green() + 0.114 * bg_color.blue()
        if brightness < 128:
            return QColor(255, 255, 255)  # 深色背景用白色字体
        else:
            return QColor(0, 0, 0)        # 浅色背景用黑色字体

    def lighten_color(self, color, percent):
        # percent: 0.0~1.0, 例如0.5表示再浅50%
        r = min(int(color.red() + (255 - color.red()) * percent), 255)
        g = min(int(color.green() + (255 - color.green()) * percent), 255)
        b = min(int(color.blue() + (255 - color.blue()) * percent), 255)
        return QColor(r, g, b)

    def darken_color(self, color, percent):
        # percent: 0.0~1.0, 例如0.5表示亮度降低50%
        r = max(int(color.red() * percent), 0)
        g = max(int(color.green() * percent), 0)
        b = max(int(color.blue() * percent), 0)
        return QColor(r, g, b)

    def set_events(self, events):
        self.events = events

    def paintCell(self, painter, rect, date):
        # 获取农历信息
        solar = Solar(date.year(), date.month(), date.day(), 0, 0, 0)
        lunar = solar.getLunar()
        lunar_day = lunar.getDay()
        lunar_month = lunar.getMonth()
        lunar_day_str = CHINESE_DAY[lunar_day - 1]
        lunar_month_str = CHINESE_MONTH[lunar_month - 1] + "月"

        # 判断节日
        festival = ""
        if (lunar_month, lunar_day) in LUNAR_FESTIVALS:
            festival = LUNAR_FESTIVALS[(lunar_month, lunar_day)]
        elif (date.month(), date.day()) in SOLAR_FESTIVALS:
            festival = SOLAR_FESTIVALS[(date.month(), date.day())]

        event_key = date.toString("yyyy-MM-dd")
        has_event = self.events and event_key in self.events and self.events[event_key]

        # 背景色优先级：今天 > 选中 > 有事件 > 普通
        if date == QDate.currentDate():
            painter.save()
            base_color = QColor(200, 220, 255)
            dark_color = self.darken_color(base_color, 0.5)
            painter.setBrush(QBrush(dark_color))
            painter.setPen(Qt.GlobalColor.transparent)
            painter.drawRect(rect)
            painter.restore()
        elif date == self.selectedDate():
            painter.save()
            painter.setBrush(QBrush(QColor(180, 210, 255)))
            painter.setPen(Qt.GlobalColor.transparent)
            painter.drawRect(rect)
            painter.restore()
        elif has_event:
            painter.save()
            base_color = QColor(255, 200, 120)  # 浅橙色
            dark_color = self.darken_color(base_color, 0.7)  # 亮度降低30%
            painter.setBrush(QBrush(dark_color))
            painter.setPen(Qt.GlobalColor.transparent)
            painter.drawRect(rect)
            painter.restore()

        # 动态计算间距，保证最小间隔
        cell_height = rect.height()
        top_offset = max(cell_height // 4, 4)
        bottom_offset = max(cell_height // 4, 4)
        center_offset = max(cell_height // 2, 8)

        # 判断是否为当前月
        current_month = self.monthShown()
        is_other_month = date.month() != current_month

        # 公历字体颜色和加粗
        if is_other_month:
            gregorian_pen = QColor(180, 180, 180)  # 更暗淡的浅灰色
            bold = False
        else:
            gregorian_pen = self.get_text_color()
            bold = True

        # 农历字体颜色（不加粗）
        if is_other_month:
            lunar_pen = QColor(200, 200, 200)  # 更暗淡的浅灰色
        else:
            lunar_pen = self.get_text_color() if self.get_text_color() == QColor(255, 255, 255) else QColor(120, 120, 120)

        # 绘制公历日期（居中偏上，字号缩小，动态间距，加粗/不加粗）
        painter.save()
        painter.setPen(gregorian_pen)
        font = painter.font()
        font.setPointSize(9)
        font.setBold(bold)
        painter.setFont(font)
        painter.drawText(rect.adjusted(0, top_offset, 0, -center_offset),
                         Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                         str(date.day()))
        painter.restore()

        # 绘制农历日期或节日（居中偏下，字号缩小，动态间距，不加粗）
        painter.save()
        font.setPointSize(8)
        font.setBold(False)
        painter.setFont(font)
        painter.setPen(lunar_pen)
        display_text = festival if festival else lunar_day_str
        painter.drawText(rect.adjusted(0, center_offset, 0, -bottom_offset),
                         Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
                         display_text)
        painter.restore()

        # super 不再绘制日期文本，避免覆盖背景色
        # super().paintCell(painter, rect, date)

class CalendarApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Intelli Calendar')
        self.setGeometry(100, 100, 500, 700)

        main_widget = QWidget()
        main_layout = QVBoxLayout()

        button_layout = QHBoxLayout()
        self.show_hide_btn = QPushButton('Show/Hide')
        self.show_hide_btn.clicked.connect(self.toggle_calendar)
        self.today_btn = QPushButton('Today')
        self.today_btn.clicked.connect(self.goto_today)
        button_layout.addWidget(self.show_hide_btn)
        button_layout.addWidget(self.today_btn)

        self.events = self.load_events()  # 事件记录，key为日期字符串，值为列表

        self.calendar = FestivalCalendarWidget(self, self.events)
        self.calendar.setGridVisible(True)
        self.calendar.selectionChanged.connect(self.update_selected_date)
        self.calendar.setLocale(QLocale(QLocale.Language.English, QLocale.Country.UnitedStates))

        self.date_label = QLabel('Selected Date:')
        self.date_label.setStyleSheet("font-size: 16px;")

        # 事件输入区
        event_layout = QHBoxLayout()
        self.event_input = QLineEdit()
        self.event_input.setPlaceholderText("Enter event")
        self.save_event_btn = QPushButton("Add Event")
        self.save_event_btn.clicked.connect(self.save_event)
        self.event_input.returnPressed.connect(self.save_event)  # 回车自动添加事件
        event_layout.addWidget(self.event_input)
        event_layout.addWidget(self.save_event_btn)

        # 事件列表区（高度提高为24%，超出显示滚动条）
        self.event_list_area = QScrollArea()
        self.event_list_area.setWidgetResizable(True)
        self.event_list_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.event_list_widget = QWidget()
        self.event_list_layout = QVBoxLayout()
        self.event_list_layout.setContentsMargins(0, 2, 0, 2)  # 上下间距缩小60%
        self.event_list_widget.setLayout(self.event_list_layout)
        self.event_list_area.setWidget(self.event_list_widget)
        self.event_list_area.setFixedHeight(int(0.24 * 530))  # 高度提高60%

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.update_selected_date()

        main_layout.addLayout(button_layout)
        main_layout.addWidget(self.calendar)
        main_layout.addWidget(self.date_label)
        main_layout.addLayout(event_layout)
        main_layout.addWidget(self.event_list_area)
        main_widget.setLayout(main_layout)
        self.setCentralWidget(main_widget)

    def load_events(self):
        if os.path.exists(EVENT_FILE):
            try:
                with open(EVENT_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    # 兼容旧格式（字符串），转为列表
                    for k, v in data.items():
                        if isinstance(v, str):
                            data[k] = [v]
                    return data
            except Exception:
                return {}
        return {}

    def save_events_to_file(self):
        try:
            with open(EVENT_FILE, "w", encoding="utf-8") as f:
                json.dump(self.events, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def toggle_calendar(self):
        self.calendar.setVisible(not self.calendar.isVisible())

    def goto_today(self):
        today = QDate.currentDate()
        self.calendar.setSelectedDate(today)
        self.calendar.showToday()

    def update_selected_date(self):
        date = self.calendar.selectedDate()
        date_str = date.toString("MMMM d, yyyy")
        solar = Solar(date.year(), date.month(), date.day(), 0, 0, 0)
        lunar = solar.getLunar()
        lunar_day = lunar.getDay()
        lunar_month = lunar.getMonth()
        lunar_day_str = CHINESE_DAY[lunar_day - 1]
        lunar_month_str = CHINESE_MONTH[lunar_month - 1] + "月"
        lunar_str = f"{lunar_month_str}{lunar_day_str}"

        festival = ""
        if (lunar_month, lunar_day) in LUNAR_FESTIVALS:
            festival = LUNAR_FESTIVALS[(lunar_month, lunar_day)]
        elif (date.month(), date.day()) in SOLAR_FESTIVALS:
            festival = SOLAR_FESTIVALS[(date.month(), date.day())]

        event_key = date.toString("yyyy-MM-dd")
        event_list = self.events.get(event_key, [])
        self.event_input.setText("")
        event_text = "; ".join(event_list) if event_list else ""
        label_text = f"Selected Date: {date_str}  农历：{lunar_str}"
        if festival:
            label_text += f"  节日：{festival}"
        if event_text:
            label_text += f"  Event: {event_text}"
        self.date_label.setText(label_text)
        self.status_bar.showMessage(label_text)
        self.calendar.set_events(self.events)
        self.calendar.update()

        # 更新事件列表区
        # 清空旧内容
        for i in reversed(range(self.event_list_layout.count())):
            item = self.event_list_layout.itemAt(i)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        # 添加新事件（最新事件在最上面，带序号，行高度缩小）
        for idx, event in enumerate(reversed(event_list)):
            row = QHBoxLayout()
            row.setSpacing(2)
            num_label = QLabel(f"{len(event_list)-idx}.")
            num_label.setFixedWidth(40)
            label = QLabel(event)
            del_btn = QPushButton("Delete")
            del_btn.setFixedWidth(60)
            # 反向索引
            del_btn.clicked.connect(lambda _, k=event_key, i=len(event_list)-idx-1: self.delete_event(k, i))
            row.addWidget(num_label)
            row.addWidget(label)
            row.addWidget(del_btn)
            row_widget = QWidget()
            row_widget.setLayout(row)
            row_widget.setMinimumHeight(40)
            row_widget.setMaximumHeight(40)
            self.event_list_layout.addWidget(row_widget)
        self.event_list_layout.addStretch()

    def save_event(self):
        date = self.calendar.selectedDate()
        event_key = date.toString("yyyy-MM-dd")
        event_text = self.event_input.text().strip()
        if event_text:
            if event_key not in self.events:
                self.events[event_key] = []
            self.events[event_key].append(event_text)
        self.save_events_to_file()
        self.event_input.setText("")
        self.update_selected_date()

    def delete_event(self, event_key, idx):
        if event_key in self.events and 0 <= idx < len(self.events[event_key]):
            self.events[event_key].pop(idx)
            if not self.events[event_key]:
                self.events.pop(event_key)
            self.save_events_to_file()
            self.update_selected_date()

    def closeEvent(self, event):
        self.save_events_to_file()
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = CalendarApp()
    ex.show()
    sys.exit(app.exec())