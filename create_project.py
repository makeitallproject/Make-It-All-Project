import signal
import sys

from datetime import datetime, time

import state

from PyQt6.QtCore import Qt, QDate, QTime
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QPushButton,
    QLineEdit,
    QCheckBox,
    QComboBox,
    QTextEdit,
    QDateEdit,
    QTimeEdit,
    QFileDialog,
)

from widgets.app_header import AppHeader


class MainWindow(QMainWindow):
    PEOPLE = [
        "Unassigned",
        "Evan",
        "Mish",
        "Charles",
        "Tobi",
        "Kipras",
        "Louis",
    ]

    def __init__(self, user: str = ""):
        super().__init__()

        self.current_user = user or state.get_user()

        self.setWindowTitle("Create New Project")
        self.resize(600, 700)
        self.setMinimumSize(450, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)

        # Header
        self.header = AppHeader("New Project", user=self.current_user)
        main_layout.addWidget(self.header)

        # Form
        form_layout = QFormLayout()
        form_layout.setSpacing(20)

        self.title_input = QLineEdit()
        self.title_input.setMinimumHeight(35)

        self.notes_input = QTextEdit()
        self.notes_input.setMinimumHeight(80)

        self.project_leader_input = QComboBox()
        self.project_leader_input.addItems(self.PEOPLE)
        self.project_leader_input.setMinimumHeight(35)

        self.due_input = QDateEdit()
        self.due_input.setCalendarPopup(True)
        self.due_input.setDate(QDate.currentDate())
        self.due_input.setDisplayFormat("dd/MM/yyyy")
        self.due_input.setMinimumHeight(35)

        # Multiple assignees section
        self.assignee_widgets = []

        self.people_container = QWidget()
        self.people_layout = QVBoxLayout(self.people_container)
        self.people_layout.setContentsMargins(0, 0, 0, 0)
        self.people_layout.setSpacing(8)

        self.add_assignee_btn = QPushButton("+ Add Assignee")
        self.add_assignee_btn.clicked.connect(self.add_assignee)

        # Add first assignee dropdown
        self.add_assignee()

        self.people_layout.addWidget(self.add_assignee_btn)

        # Documents form container
        self.docs_container = QWidget()

        docs_layout = QHBoxLayout(self.docs_container)
        docs_layout.setContentsMargins(0, 0, 0, 0)

        self.docs_input = QLineEdit()
        self.docs_input.setPlaceholderText("No file selected...")
        self.docs_input.setReadOnly(True)
        self.docs_input.setMinimumHeight(35)

        self.docs_btn = QPushButton("Browse...")
        self.docs_btn.setMinimumHeight(35)
        self.docs_btn.clicked.connect(self.browse_for_document)

        docs_layout.addWidget(self.docs_input)
        docs_layout.addWidget(self.docs_btn)

        # Form rows
        form_layout.addRow("Project title", self.title_input)
        form_layout.addRow("Project notes", self.notes_input)
        form_layout.addRow(
            "Assign team leader to",
            self.project_leader_input
        )
        form_layout.addRow("Due date", self.due_input)
        form_layout.addRow("Assign to", self.people_container)
        form_layout.addRow("Documents", self.docs_container)

        main_layout.addLayout(form_layout)

        main_layout.addStretch()

        # Bottom buttons
        bottom_layout = QHBoxLayout()

        back_btn = QPushButton("Back")
        back_btn.setFixedSize(100, 45)
        back_btn.clicked.connect(self.clicked_back_btn)

        self.submit_btn = QPushButton("Submit")
        self.submit_btn.setFixedSize(120, 45)
        self.submit_btn.setEnabled(False)
        self.submit_btn.clicked.connect(self.submit)

        bottom_layout.addWidget(back_btn)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.submit_btn)

        main_layout.addLayout(bottom_layout)

        self.title_input.textChanged.connect(self.validate_form)

    def add_assignee(self):
        """Create another assignee dropdown."""

        combo = QComboBox()
        combo.addItems(self.PEOPLE)
        combo.setMinimumHeight(35)

        # Insert above the add button
        if hasattr(self, "add_assignee_btn"):
            self.people_layout.insertWidget(
                self.people_layout.count(),
                combo,
            )
        else:
            self.people_layout.addWidget(combo)

        self.assignee_widgets.append(combo)

    def set_user(self, user: str) -> None:
        self.current_user = user or state.get_user()
        self.header.set_user(self.current_user)

    def submit(self):
        """Add the completed form to the shared task store."""

        title = self.title_input.text().strip()

        if not title:
            return

        project_leader = self.project_leader_input.currentText()

        assignees = []

        for combo in self.assignee_widgets:
            person = combo.currentText()

            if person != "Unassigned":
                assignees.append(person)

        # Remove duplicates while preserving order
        assignees = list(dict.fromkeys(assignees))

        due = datetime.combine(
            self.due_input.date().toPyDate(),
            time.min,
        )

        state.add_task(
            {
                "name": title,
                "notes": self.notes_input.toPlainText().strip(),
                "leader_Assignee": (
                    None
                    if project_leader == "Unassigned"
                    else project_leader
                ),
                "assignee": assignees if assignees else None,
                "due": due,
                "finished": None,
                "column": "To Do",
                "completed": False,
                "subtasks": [],
            }
        )

        # Reset form
        self.title_input.clear()
        self.notes_input.clear()
        self.project_leader_input.setCurrentIndex(0)
        self.due_input.setDate(QDate.currentDate())
        self.docs_input.clear()

        # Reset assignee dropdowns
        for combo in self.assignee_widgets:
            combo.deleteLater()

        self.assignee_widgets.clear()
        self.add_assignee()

        self.hide()

    def toggle_reminders(self, checked):
        self.reminders_container.setVisible(checked)

    def validate_form(self):
        self.submit_btn.setEnabled(
            bool(self.title_input.text().strip())
        )

    def browse_for_document(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Document",
            "",
            "All Files (*)",
        )

        if file_path:
            self.docs_input.setText(file_path)

    def clicked_back_btn(self):
        self.hide()


if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    app = QApplication(sys.argv)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())