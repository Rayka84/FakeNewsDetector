import os
import sys
BASE = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QTextEdit, QVBoxLayout, QWidget
from src.predict import predict_news
STYLE = '\nQWidget { font-size: 11pt; }\nQLineEdit, QPlainTextEdit, QTextEdit { border: 1px solid #999; border-radius: 4px; padding: 4px;\n    selection-background-color: #3375d6; selection-color: white; }\nQPushButton { padding: 8px; background: #2d6cdf; color: white; border-radius: 4px; }\nQPushButton:hover { background: #2458b8; }\n'

def rtl(widget):
    widget.setLayoutDirection(Qt.RightToLeft)

class Worker(QThread):
    done = Signal(dict)

    def __init__(self, t, x, s):
        super().__init__()
        self.a = (t, x, s)

    def run(self):
        try:
            self.done.emit(predict_news(*self.a))
        except Exception as e:
            self.done.emit({'error': str(e)})

class Win(QWidget):

    def __init__(self):
        super().__init__()
        self.setWindowTitle('Fake News Detector')
        self.resize(660, 700)
        rtl(self)
        lay = QVBoxLayout(self)
        self.title = QLineEdit()
        self.text = QPlainTextEdit()
        self.src = QLineEdit()
        self.res = QTextEdit()
        self.res.setReadOnly(True)
        for label, w in (('عنوان خبر', self.title), ('متن خبر', self.text), ('منبع (اختیاری)', self.src)):
            lb = QLabel(label)
            lb.setAlignment(Qt.AlignRight | Qt.AlignAbsolute | Qt.AlignVCenter)
            lay.addWidget(lb)
            lay.addWidget(w)
        self.text.setMaximumHeight(200)
        btn = QPushButton('تحلیل خبر')
        self.btn = btn
        btn.clicked.connect(self.analyze)
        lay.addWidget(btn)
        lb = QLabel('نتیجه تحلیل')
        lb.setAlignment(Qt.AlignRight | Qt.AlignAbsolute)
        lay.addWidget(lb)
        lay.addWidget(self.res, 1)
        for w in (self.title, self.src):
            w.setAlignment(Qt.AlignRight | Qt.AlignAbsolute)
            w.setLayoutDirection(Qt.RightToLeft)
        for w in (self.text, self.res):
            w.setLayoutDirection(Qt.RightToLeft)
            opt = w.document().defaultTextOption()
            opt.setTextDirection(Qt.RightToLeft)
            opt.setAlignment(Qt.AlignRight | Qt.AlignAbsolute)
            w.document().setDefaultTextOption(opt)

    def analyze(self):
        title, text = (self.title.text().strip(), self.text.toPlainText().strip())
        if not (title or text):
            QMessageBox.warning(self, 'هشدار', 'عنوان یا متن را وارد کنید.')
            return
        self.btn.setEnabled(False)
        self.res.setHtml("<div dir='rtl' align='right'>در حال بررسی منبع و جست\u200cوجوی خبر در وب ... (چند ثانیه صبر کنید)</div>")
        src = self.src.text().strip() or None
        self.worker = Worker(title, text, src)
        self.worker.done.connect(self.show_result)
        self.worker.start()

    def show_result(self, r):
        self.btn.setEnabled(True)
        if 'error' in r:
            self.res.setHtml("<div dir='rtl' align='right'>خطا: " + r['error'] + '</div>')
            return
        out = [f"برچسب: {('جعلی' if r['label'] == 'fake' else 'معتبر')}", f"امتیاز اعتبار: {r['credibility_score']}/100 ({r['level']})", f"احتمال جعلی: {r['fake_probability']:.1%} | احتمال معتبر: {r['real_probability']:.1%}", '', 'خبرهای مشابه یافت\u200cشده: ' + r['similar_verdict']]
        if r['similar_news']:
            out += ['- ' + x for x in r['similar_news']]
        if r['evidence']:
            out += ['', 'شواهد بررسی وب:'] + ['- ' + x for x in r['evidence']]
        if r['reasons']:
            out += ['', 'نشانه\u200cهای مشکوک:'] + ['- ' + x for x in r['reasons']]
        out += ['', r['disclaimer']]
        import html
        body = ''.join((f"<div dir='rtl' align='right'>{html.escape(l) or '&nbsp;'}</div>" for l in out))
        self.res.setHtml(f"<div dir='rtl' align='right'>{body}</div>")
if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    app.setWindowIcon(QIcon(os.path.join(BASE, 'assets', 'app_icon.ico')))
    app.setApplicationName('Fake News Detector')
    app.setLayoutDirection(Qt.RightToLeft)
    w = Win()
    w.show()
    sys.exit(app.exec())
