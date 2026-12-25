"""Local webcam enrollment and matching for consenting participants."""
import os
import sqlite3
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import cv2
import numpy as np
from PIL import Image, ImageTk

SIZE = 128
SAMPLES = 12
THRESHOLD = 65.0


def data_path():
    return Path(os.getenv('LOCALAPPDATA', Path.home() / '.local' / 'share')) / 'FaceDesktop' / 'profiles.sqlite3'


class Gallery:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS profiles (id INTEGER PRIMARY KEY, name TEXT UNIQUE)')
        self.db.execute('CREATE TABLE IF NOT EXISTS samples (profile INTEGER, pixels BLOB)')
        self.names = {}
        self.model = None
        self.train()

    def train(self):
        self.names = dict(self.db.execute('SELECT id, name FROM profiles'))
        rows = self.db.execute('SELECT profile, pixels FROM samples').fetchall()
        self.model = None
        if rows:
            faces = [np.frombuffer(p, np.uint8).reshape(SIZE, SIZE) for _, p in rows]
            self.model = cv2.face.LBPHFaceRecognizer_create()
            self.model.train(faces, np.array([i for i, _ in rows], dtype=np.int32))

    def add(self, name, images):
        name = name.strip()
        if not name.isprintable() or len(name) > 40:
            raise ValueError('Enter a profile name of 1–40 characters.')
        if len(images) != SAMPLES or any(i.shape != (SIZE, SIZE) or i.dtype != np.uint8 for i in images):
            raise ValueError('Incomplete enrollment.')
        with self.db:
            key = self.db.execute('INSERT INTO profiles(name) VALUES (?)', (name,)).lastrowid
            self.db.executemany('INSERT INTO samples VALUES (?, ?)', [(key, i.tobytes()) for i in images])
        self.train()

    def remove(self, name):
        with self.db:
            self.db.execute('DELETE FROM samples WHERE profile IN (SELECT id FROM profiles WHERE name=?)', (name,))
            self.db.execute('DELETE FROM profiles WHERE name=?', (name,))
        self.train()

    def match(self, face):
        if self.model is None:
            return 'Unknown'
        key, distance = self.model.predict(face)
        return self.names[key] if distance <= THRESHOLD else 'Unknown'


class App:
    def __init__(self, root, gallery):
        self.root, self.gallery = root, gallery
        self.camera = None
        self.pending = []
        self.enrolling = None
        self.tick = 0
        self.timer = None
        root.title('Face Recognition Desktop')
        root.protocol('WM_DELETE_WINDOW', self.close)
        panel = ttk.Frame(root, padding=16)
        panel.pack(fill='both', expand=True)
        ttk.Label(panel, text='Local face recognition', font=('Segoe UI', 18, 'bold')).pack(anchor='w')
        ttk.Label(panel, text='Use only with permission. Profiles are stored on this device.').pack(anchor='w')
        self.preview = ttk.Label(panel, text='Camera off', anchor='center')
        self.preview.pack(pady=12)
        row = ttk.Frame(panel)
        row.pack()
        self.port = ttk.Spinbox(row, from_=0, to=20, width=4)
        self.port.set('0')
        self.port.pack(side='left')
        for label, command in [('Start camera', self.start), ('Stop', self.stop), ('Enroll', self.enroll), ('Delete profile', self.delete)]:
            ttk.Button(row, text=label, command=command).pack(side='left', padx=3)
        self.name = ttk.Combobox(panel, values=list(gallery.names.values()))
        self.name.pack(fill='x', pady=8)
        self.status = ttk.Label(panel, text='Enter a name or select a saved profile.', wraplength=600)
        self.status.pack()
        self.detector = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        if self.detector.empty():
            raise RuntimeError('OpenCV face detector is missing.')

    def start(self):
        if self.camera is not None:
            return
        try:
            port = int(self.port.get())
            if not 0 <= port <= 20:
                raise ValueError
        except ValueError:
            self.status.config(text='Use a camera index from 0 to 20.')
            return
        self.camera = cv2.VideoCapture(port)
        if not self.camera.isOpened():
            self.stop()
            self.status.config(text='Cannot open camera. Check permissions and camera index.')
            return
        self.refresh()

    def stop(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.camera is not None:
            self.camera.release()
            self.camera = None
        self.enrolling = None
        self.pending.clear()
        self.preview.config(image='', text='Camera off')
        self.status.config(text='Camera stopped.')

    def enroll(self):
        name = self.name.get().strip()
        if self.camera is None or not name.isprintable() or len(name) > 40 or name in self.gallery.names.values():
            self.status.config(text='Start the camera and enter a new profile name (1–40 characters).')
            return
        self.enrolling = name
        self.pending.clear()

    def delete(self):
        name = self.name.get().strip()
        if name in self.gallery.names.values() and messagebox.askyesno('Delete profile', f'Delete {name} and all saved samples?'):
            self.gallery.remove(name)
            self.name.set('')
            self.name.config(values=list(self.gallery.names.values()))
            self.status.config(text='Profile deleted.')

    def refresh(self):
        if self.camera is None:
            return
        ok, frame = self.camera.read()
        if not ok:
            self.stop()
            self.status.config(text='Camera disconnected.')
            return
        frame = cv2.resize(frame, (640, 480))
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        boxes = self.detector.detectMultiScale(gray, 1.2, 5, minSize=(80, 80))
        text = 'Show one face to the camera.'
        if len(boxes) == 1:
            x, y, w, h = boxes[0]
            face = cv2.equalizeHist(cv2.resize(gray[y:y+h, x:x+w], (SIZE, SIZE)))
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 180, 110), 2)
            if self.enrolling:
                if self.tick % 4 == 0:
                    self.pending.append(face)
                text = f'Capturing {len(self.pending)}/{SAMPLES} — turn slightly.'
                if len(self.pending) == SAMPLES:
                    self.gallery.add(self.enrolling, self.pending)
                    self.name.config(values=list(self.gallery.names.values()))
                    self.pending.clear()
                    self.enrolling = None
            else:
                text = 'Match: ' + self.gallery.match(face)
        self.tick += 1
        self.status.config(text=text)
        self.preview.image = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
        self.preview.config(image=self.preview.image)
        self.timer = self.root.after(70, self.refresh)

    def close(self):
        self.stop()
        self.gallery.db.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        app = App(root, Gallery(data_path()))
        if sys.argv[1:] == ['--smoke-test']:
            root.update()
            app.close()
            return
        root.mainloop()
    except (OSError, sqlite3.Error, RuntimeError, cv2.error) as error:
        if sys.argv[1:] == ['--smoke-test']:
            raise
        messagebox.showerror('Face Recognition Desktop', str(error))
        root.destroy()


if __name__ == '__main__':
    main()
