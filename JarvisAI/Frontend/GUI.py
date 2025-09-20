from PyQt5.QtWidgets import (QApplication, QMainWindow, QTextEdit, QStackedWidget, QWidget, 
                             QLineEdit, QGridLayout, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QFrame, QLabel, QSizePolicy)
from PyQt5.QtGui import QIcon, QPainter, QMovie, QColor, QTextCharFormat, QFont, QPixmap, QTextBlockFormat, QPen, QBrush
from PyQt5.QtCore import Qt, QSize, QTimer, QPropertyAnimation, QRect, pyqtProperty
import sys
import os
import math

# Load environment variables
try:
    from dotenv import dotenv_values
    env_vars = dotenv_values(".env")
    Assistantname = env_vars.get("Assistantname", "Assistant")
except:
    Assistantname = "Assistant"

old_chat_message = ""

# Directory paths
current_dir = os.getcwd()
TempDirPath = os.path.join(current_dir, "Frontend", "Files")
GraphicsDirPath = os.path.join(current_dir, "Frontend", "Graphics")

# Create directories if they don't exist
os.makedirs(TempDirPath, exist_ok=True)
os.makedirs(GraphicsDirPath, exist_ok=True)

def AnswerModifier(Answer):
    lines = Answer.split('\n')
    non_empty_lines = [line.strip() for line in lines if line.strip()]
    modified_answer = '\n'.join(non_empty_lines)
    return modified_answer

def QueryModifier(Query):
    new_query = Query.lower().strip()
    query_words = new_query.split()
    question_words = ['how','what','who','where','when','why','which','whom','can you',"what's", "where's","how's"]

    if any(word + " " in new_query for word in question_words):
        if query_words[-1][-1] in ['.','?','!']:
            new_query = new_query[:-1] + "?"
        else:
            new_query += "?"
    else:
        if query_words[-1][-1] in ['.','?','!']:
            new_query = new_query[:-1] + '.'
        else:
            new_query += '.'

    return new_query.capitalize()

def SetMicrophoneStatus(Command):
    try:
        with open(os.path.join(TempDirPath, 'Mic.data'), 'w', encoding='utf-8') as file:
            file.write(Command)
    except:
        pass

def GetMicrophoneStatus():
    try:
        with open(os.path.join(TempDirPath, 'Mic.data'), 'r', encoding='utf-8') as file:
            Status = file.read().strip()
        return Status
    except:
        return "False"

def SetAssistantStatus(Status):
    try:
        with open(os.path.join(TempDirPath, 'Status.data'), 'w', encoding='utf-8') as file:
            file.write(Status)
    except:
        pass

def GetAssistantStatus():
    try:
        with open(os.path.join(TempDirPath, 'Status.data'), 'r', encoding='utf-8') as file:
            Status = file.read()
        return Status
    except:
        return "Ready"

def SaveQueryText(query):
    """Save user query to file"""
    try:
        with open(os.path.join(TempDirPath, 'Query.data'), 'w', encoding='utf-8') as file:
            file.write(query)
    except:
        pass

def GetQueryText():
    """Get user query from file"""
    try:
        with open(os.path.join(TempDirPath, 'Query.data'), 'r', encoding='utf-8') as file:
            query = file.read().strip()
        return query
    except:
        return ""

def MicButtonInitiated():
    SetMicrophoneStatus("True")
    SetAssistantStatus("Listening...")

def MicButtonClosed():
    SetMicrophoneStatus("False")
    SetAssistantStatus("Ready")

def GraphicsDirectoryPath(Filename):
    return os.path.join(GraphicsDirPath, Filename)

def TempDirectoryPath(Filename):
    return os.path.join(TempDirPath, Filename)

def ShowTextToScreen(Text):
    try:
        with open(os.path.join(TempDirPath, 'Responses.data'), 'w', encoding='utf-8') as file:
            file.write(Text)
    except:
        pass

# Initialize default files
SetAssistantStatus("Ready")
SetMicrophoneStatus("False")

class AnimatedRingWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(300, 300)
        
        # Animation properties
        self._rotation = 0
        self._pulse_scale = 1.0
        self._glow_intensity = 0.5
        self._listening_mode = False
        
        # Animation timers
        self.rotation_timer = QTimer()
        self.rotation_timer.timeout.connect(self.update_rotation)
        self.rotation_timer.start(50)  # 20 FPS
        
        self.pulse_timer = QTimer()
        self.pulse_timer.timeout.connect(self.update_pulse)
        self.pulse_timer.start(30)  # Pulse animation
        
        self.frame_counter = 0
        
    def set_listening_mode(self, listening):
        """Set the listening mode for visual feedback"""
        self._listening_mode = listening
        if listening:
            self.rotation_timer.start(30)  # Faster rotation when listening
        else:
            self.rotation_timer.start(50)  # Normal rotation speed
        
    def update_rotation(self):
        rotation_speed = 4 if self._listening_mode else 2
        self._rotation = (self._rotation + rotation_speed) % 360
        self.update()
        
    def update_pulse(self):
        self.frame_counter += 1
        if self._listening_mode:
            # More intense pulsing when listening
            self._pulse_scale = 0.8 + 0.3 * math.sin(self.frame_counter * 0.2)
            self._glow_intensity = 0.5 + 0.5 * math.sin(self.frame_counter * 0.25)
        else:
            # Gentle pulsing when idle
            self._pulse_scale = 0.9 + 0.1 * math.sin(self.frame_counter * 0.1)
            self._glow_intensity = 0.3 + 0.4 * math.sin(self.frame_counter * 0.15)
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Get widget center
        center_x = self.width() // 2
        center_y = self.height() // 2
        
        # Apply rotation transform
        painter.translate(center_x, center_y)
        painter.rotate(self._rotation)
        painter.translate(-center_x, -center_y)
        
        # Calculate ring dimensions with pulse
        base_radius = 100
        ring_width = 20
        outer_radius = int(base_radius * self._pulse_scale)
        inner_radius = outer_radius - ring_width
        
        # Choose colors based on listening state
        if self._listening_mode:
            main_color = QColor(255, 100, 100, 220)  # Red when listening
            bright_color = QColor(255, 150, 150, 255)
            glow_color_base = (255, 50, 50)
        else:
            main_color = QColor(0, 180, 255, 200)  # Blue when idle
            bright_color = QColor(100, 200, 255, 255)
            glow_color_base = (0, 150, 255)
        
        # Draw outer glow effect
        for i in range(10):
            glow_alpha = int(30 * self._glow_intensity * (1 - i/10))
            glow_color = QColor(glow_color_base[0], glow_color_base[1], glow_color_base[2], glow_alpha)
            glow_pen = QPen(glow_color, ring_width + i*2)
            painter.setPen(glow_pen)
            painter.drawEllipse(center_x - outer_radius - i, center_y - outer_radius - i, 
                              2*(outer_radius + i), 2*(outer_radius + i))
        
        # Draw main ring
        main_pen = QPen(main_color, ring_width)
        painter.setPen(main_pen)
        painter.drawEllipse(center_x - outer_radius, center_y - outer_radius, 
                          2*outer_radius, 2*outer_radius)
        
        # Draw inner bright ring
        bright_pen = QPen(bright_color, 3)
        painter.setPen(bright_pen)
        painter.drawEllipse(center_x - outer_radius + ring_width//2, 
                          center_y - outer_radius + ring_width//2, 
                          2*(outer_radius - ring_width//2), 
                          2*(outer_radius - ring_width//2))
        
        # Draw center dot
        center_color = QColor(255, 255, 255, 180)
        center_brush = QBrush(center_color)
        painter.setBrush(center_brush)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(center_x - 3, center_y - 3, 6, 6)

class MicrophoneButton(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(100, 100)
        self.toggled = False
        self.hover = False
        
    def mousePressEvent(self, event):
        self.toggle_mic()
        
    def enterEvent(self, event):
        self.hover = True
        self.update()
        
    def leaveEvent(self, event):
        self.hover = False
        self.update()
        
    def toggle_mic(self):
        if self.toggled:
            MicButtonClosed()
        else:
            MicButtonInitiated()
        self.toggled = not self.toggled
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        center_x = self.width() // 2
        center_y = self.height() // 2
        
        # Button background with enhanced visual feedback
        if self.toggled:
            bg_color = QColor(255, 80, 80, 220)  # Brighter red when active
            # Add pulsing effect for recording state
            pulse = 0.8 + 0.2 * math.sin(QTimer().remainingTime() * 0.01)
            bg_color.setAlpha(int(220 * pulse))
        elif self.hover:
            bg_color = QColor(120, 120, 120, 180)
        else:
            bg_color = QColor(60, 60, 60, 150)
            
        painter.setBrush(QBrush(bg_color))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(10, 10, 80, 80)
        
        # Microphone icon
        icon_color = QColor(255, 255, 255) if not self.toggled else QColor(255, 200, 200)
        painter.setPen(QPen(icon_color, 3))
        
        if self.toggled:
            # Draw recording indicator (pulsing circle)
            painter.setBrush(QBrush(icon_color))
            painter.drawEllipse(center_x - 8, center_y - 8, 16, 16)
            # Add outer ring to show recording
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(QColor(255, 100, 100, 150), 2))
            painter.drawEllipse(center_x - 12, center_y - 12, 24, 24)
        else:
            # Draw microphone
            painter.setBrush(Qt.NoBrush)
            # Mic body
            painter.drawRoundedRect(center_x - 8, center_y - 15, 16, 25, 8, 8)
            # Mic stand
            painter.drawLine(center_x, center_y + 10, center_x, center_y + 25)
            # Mic base
            painter.drawLine(center_x - 10, center_y + 25, center_x + 10, center_y + 25)

class ChatSection(QWidget):
    def __init__(self):
        super(ChatSection, self).__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 40, 40, 100)
        layout.setSpacing(10)

        self.chat_text_edit = QTextEdit()
        self.chat_text_edit.setReadOnly(True)
        self.chat_text_edit.setTextInteractionFlags(Qt.NoTextInteraction)
        self.chat_text_edit.setFrameStyle(QFrame.NoFrame)
        layout.addWidget(self.chat_text_edit)

        self.setStyleSheet("background-color: black;")
        self.setSizePolicy(QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding))

        # Add animated ring
        self.ring_widget = AnimatedRingWidget()
        layout.addWidget(self.ring_widget, alignment=Qt.AlignRight | Qt.AlignBottom)

        self.label = QLabel("Ready")
        self.label.setStyleSheet("color: white; font-size: 16px; margin-right: 195px; border: none; margin-top: -30px;")
        self.label.setAlignment(Qt.AlignRight)
        layout.addWidget(self.label)

        font = QFont()
        font.setPointSize(13)
        self.chat_text_edit.setFont(font)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.loadMessages)
        self.timer.timeout.connect(self.updateStatus)
        self.timer.start(100)

        self.last_status = ""

        self.setStyleSheet("""
            QScrollBar:vertical {
                border: none;
                background: black;
                width: 10px;
                margin: 0px 0px 0px 0px;
            }
            QScrollBar::handle:vertical {
                background: white;
                min-height: 20px;
            }
            QScrollBar::add-line:vertical {
                background: black;
                subcontrol-position: bottom;
                subcontrol-origin: margin;
                height: 10px;
            }
            QScrollBar::sub-line:vertical {
                background: black;
                subcontrol-position: top;
                subcontrol-origin: margin;
                height: 10px;
            }
            QScrollBar::up-arrow:vertical, QScrollBar::down-arrow:vertical {
                border: none;
                background: none;
                color: none;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
            }
        """)

    def loadMessages(self):
        global old_chat_message
        try:
            with open(os.path.join(TempDirPath, 'Responses.data'), 'r', encoding='utf-8') as file:
                messages = file.read()
            if messages and messages != old_chat_message:
                self.addMessage(message=messages, color='White', sender='Assistant')
                old_chat_message = messages
        except FileNotFoundError:
            pass
        
        # Also check for user queries
        try:
            query = GetQueryText()
            if query and hasattr(self, 'last_query') and query != self.last_query:
                self.addMessage(message=query, color='lightblue', sender='You')
                self.last_query = query
            elif query and not hasattr(self, 'last_query'):
                self.last_query = query
        except:
            pass

    def updateStatus(self):
        try:
            status = GetAssistantStatus()
            if status != self.last_status:
                self.label.setText(status)
                # Update ring animation based on status
                is_listening = "listening" in status.lower()
                self.ring_widget.set_listening_mode(is_listening)
                self.last_status = status
        except:
            self.label.setText("Ready")

    def addMessage(self, message, color, sender=None):
        cursor = self.chat_text_edit.textCursor()
        
        # Add sender label if provided
        if sender:
            sender_format = QTextCharFormat()
            sender_format.setForeground(QColor('yellow'))
            sender_format.setFontWeight(QFont.Bold)
            block_format = QTextBlockFormat()
            block_format.setTopMargin(15)
            block_format.setLeftMargin(10)
            cursor.setBlockFormat(block_format)
            cursor.setCharFormat(sender_format)
            cursor.insertText(f"{sender}:\n")
        
        # Add the message
        format = QTextCharFormat()
        formatm = QTextBlockFormat()
        formatm.setTopMargin(5 if sender else 10)
        formatm.setLeftMargin(10)
        format.setForeground(QColor(color))
        cursor.setCharFormat(format)
        cursor.setBlockFormat(formatm)
        cursor.insertText(message + "\n")
        
        self.chat_text_edit.setTextCursor(cursor)
        self.chat_text_edit.verticalScrollBar().setValue(
            self.chat_text_edit.verticalScrollBar().maximum()
        )

class InitialScreen(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        desktop = QApplication.desktop()
        screen_width = desktop.screenGeometry().width()
        screen_height = desktop.screenGeometry().height()
        
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)

        # Animated ring light
        self.ring_widget = AnimatedRingWidget()
        
        # Status label with enhanced styling
        self.label = QLabel("Ready")
        self.label.setStyleSheet("""
            color: white; 
            font-size: 24px; 
            font-weight: bold;
            margin: 20px;
            padding: 10px;
            border: 2px solid rgba(255, 255, 255, 0.3);
            border-radius: 10px;
            background-color: rgba(0, 0, 0, 0.5);
        """)
        self.label.setAlignment(Qt.AlignCenter)
        
        # Microphone button
        self.mic_button = MicrophoneButton()
        
        content_layout.addStretch()
        content_layout.addWidget(self.ring_widget, alignment=Qt.AlignCenter)
        content_layout.addWidget(self.label, alignment=Qt.AlignCenter)
        content_layout.addWidget(self.mic_button, alignment=Qt.AlignCenter)
        content_layout.addStretch()
        
        self.setLayout(content_layout)
        self.setFixedHeight(screen_height)
        self.setFixedWidth(screen_width)
        self.setStyleSheet("background-color: black;")
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.updateStatus)
        self.timer.start(100)
        
        self.last_status = ""

    def updateStatus(self):
        try:
            status = GetAssistantStatus()
            if status != self.last_status:
                self.label.setText(status)
                # Update ring animation and label color based on status
                is_listening = "listening" in status.lower()
                self.ring_widget.set_listening_mode(is_listening)
                
                # Change label color based on status
                if is_listening:
                    self.label.setStyleSheet("""
                        color: #ff6666; 
                        font-size: 24px; 
                        font-weight: bold;
                        margin: 20px;
                        padding: 10px;
                        border: 2px solid rgba(255, 100, 100, 0.5);
                        border-radius: 10px;
                        background-color: rgba(50, 0, 0, 0.5);
                    """)
                elif "processing" in status.lower() or "thinking" in status.lower():
                    self.label.setStyleSheet("""
                        color: #ffff66; 
                        font-size: 24px; 
                        font-weight: bold;
                        margin: 20px;
                        padding: 10px;
                        border: 2px solid rgba(255, 255, 100, 0.5);
                        border-radius: 10px;
                        background-color: rgba(50, 50, 0, 0.5);
                    """)
                else:
                    self.label.setStyleSheet("""
                        color: white; 
                        font-size: 24px; 
                        font-weight: bold;
                        margin: 20px;
                        padding: 10px;
                        border: 2px solid rgba(255, 255, 255, 0.3);
                        border-radius: 10px;
                        background-color: rgba(0, 0, 0, 0.5);
                    """)
                
                self.last_status = status
        except:
            self.label.setText("Ready")

class MessageScreen(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        desktop = QApplication.desktop()
        screen_width = desktop.screenGeometry().width()
        screen_height = desktop.screenGeometry().height()
        
        layout = QVBoxLayout()
        chat_section = ChatSection()
        layout.addWidget(chat_section)
        
        self.setLayout(layout)
        self.setStyleSheet("background-color: black;")
        self.setFixedHeight(screen_height)
        self.setFixedWidth(screen_width)

class CustomTopBar(QWidget):
    def __init__(self, parent, stacked_widget):
        super().__init__(parent)
        self.stacked_widget = stacked_widget
        self.initUI()

    def initUI(self):
        self.setFixedHeight(50)
        layout = QHBoxLayout(self)
        layout.setAlignment(Qt.AlignRight)

        # Home button
        home_button = QPushButton("🏠 Home")
        home_button.setStyleSheet("height:40px; background-color:white; color: black; font-size: 14px; padding: 5px 15px; border-radius: 5px;")
        home_button.clicked.connect(self.showInitialScreen)

        # Message button
        message_button = QPushButton("💬 Message")
        message_button.setStyleSheet("height:40px; background-color:white; color: black; font-size: 14px; padding: 5px 15px; border-radius: 5px;")
        message_button.clicked.connect(self.showMessageScreen)

        # Minimize button
        minimize_button = QPushButton("−")
        minimize_button.setStyleSheet("height:40px; width:40px; background-color:white; color: black; font-size: 20px; border-radius: 5px;")
        minimize_button.clicked.connect(self.minimizeWindow)

        # Maximize button
        self.maximize_button = QPushButton("□")
        self.maximize_button.setStyleSheet("height:40px; width:40px; background-color:white; color: black; font-size: 16px; border-radius: 5px;")
        self.maximize_button.clicked.connect(self.maximizeWindow)

        # Close button
        close_button = QPushButton("×")
        close_button.setStyleSheet("height:40px; width:40px; background-color:red; color: white; font-size: 20px; border-radius: 5px;")
        close_button.clicked.connect(self.closeWindow)

        layout.addWidget(home_button)
        layout.addWidget(message_button)
        layout.addWidget(minimize_button)
        layout.addWidget(self.maximize_button)
        layout.addWidget(close_button)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(40, 40, 40))
        super().paintEvent(event)

    def minimizeWindow(self):
        self.parent().showMinimized()

    def maximizeWindow(self):
        if self.parent().isMaximized():
            self.parent().showNormal()
            self.maximize_button.setText("□")
        else:
            self.parent().showMaximized()
            self.maximize_button.setText("❐")

    def closeWindow(self):
        self.parent().close()

    def showMessageScreen(self):
        self.stacked_widget.setCurrentIndex(1)

    def showInitialScreen(self):
        self.stacked_widget.setCurrentIndex(0)

class MainWindow(QMainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.initUI()

    def initUI(self):
        desktop = QApplication.desktop()
        screen_width = desktop.screenGeometry().width()
        screen_height = desktop.screenGeometry().height()
        
        stacked_widget = QStackedWidget(self)
        initial_screen = InitialScreen()
        message_screen = MessageScreen()
        
        stacked_widget.addWidget(initial_screen)
        stacked_widget.addWidget(message_screen)
        
        self.setGeometry(0, 0, screen_width, screen_height)
        self.setStyleSheet("background-color: black;")
        
        top_bar = CustomTopBar(self, stacked_widget)
        self.setMenuWidget(top_bar)
        self.setCentralWidget(stacked_widget)

def GraphicalUserInterface():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec_()

# Run the application
if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec_())