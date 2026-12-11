import signal
import sys

from datetime import datetime, time

import state

from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QPushButton,
    QLineEdit,
    QComboBox,
    QTextEdit,
    QDateEdit,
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

        self.project = None

        self.current_user = user or state.get_user()

        self.setWindowTitle("Edit Project")
        self.resize(600, 700)
        self.setMinimumSize(450, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)

        # Header
        self.header = AppHeader(
            "Edit Project",
            user=self.current_user
        )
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

        #
        # Assignees Section
        #
        self.assignee_widgets = []

        self.people_container = QWidget()
        self.people_layout = QVBoxLayout(self.people_container)
        self.people_layout.setContentsMargins(0, 0, 0, 0)
        self.people_layout.setSpacing(6)

        self.add_assignee_btn = QPushButton("+ Add Assignee")
        self.add_assignee_btn.clicked.connect(
            self.add_assignee
        )

        self.add_assignee()

        self.people_layout.addWidget(
            self.add_assignee_btn
        )

        #
        # Documents
        #
        self.docs_container = QWidget()

        docs_layout = QHBoxLayout(self.docs_container)
        docs_layout.setContentsMargins(0, 0, 0, 0)

        self.docs_input = QLineEdit()
        self.docs_input.setPlaceholderText(
            "No file selected..."
        )
        self.docs_input.setReadOnly(True)
        self.docs_input.setMinimumHeight(35)

        self.docs_btn = QPushButton("Browse...")
        self.docs_btn.setMinimumHeight(35)
        self.docs_btn.clicked.connect(
            self.browse_for_document
        )

        docs_layout.addWidget(self.docs_input)
        docs_layout.addWidget(self.docs_btn)

        #
        # Form Rows
        #
        form_layout.addRow(
            "Project title",
            self.title_input
        )
        form_layout.addRow(
            "Project notes",
            self.notes_input
        )
        form_layout.addRow(
            "Assign team leader to",
            self.project_leader_input
        )
        form_layout.addRow(
            "Due date",
            self.due_input
        )
        form_layout.addRow(
            "Assign to",
            self.people_container
        )
        form_layout.addRow(
            "Documents",
            self.docs_container
        )

        main_layout.addLayout(form_layout)

        main_layout.addStretch()

        #
        # Bottom Buttons
        #
        bottom_layout = QHBoxLayout()

        back_btn = QPushButton("Back")
        back_btn.setFixedSize(100, 45)
        back_btn.clicked.connect(
            self.clicked_back_btn
        )

        self.submit_btn = QPushButton("Save")
        self.submit_btn.setFixedSize(120, 45)
        self.submit_btn.setEnabled(False)
        self.submit_btn.clicked.connect(
            self.submit
        )

        bottom_layout.addWidget(back_btn)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.submit_btn)

        main_layout.addLayout(bottom_layout)

        self.title_input.textChanged.connect(
            self.validate_form
        )

    #
    # Assignee Helpers
    #

    def add_assignee(
        self,
        selected_person="Unassigned"
    ):
        combo = QComboBox()
        combo.addItems(self.PEOPLE)
        combo.setMinimumHeight(35)

        index = combo.findText(
            selected_person
        )

        if index >= 0:
            combo.setCurrentIndex(index)

        self.people_layout.insertWidget(
            self.people_layout.count() - 1,
            combo
        )

        self.assignee_widgets.append(combo)

    def clear_assignees(self):
        for combo in self.assignee_widgets:
            combo.deleteLater()

        self.assignee_widgets.clear()

    #
    # Load Existing Project
    #

    def load_project(self, project):
        """
        Load existing project data into the form.
        """

        self.project = project

        #
        # Title
        #
        self.title_input.setText(
            project.get("name", "")
        )

        #
        # Notes
        #
        self.notes_input.setPlainText(
            project.get("notes", "")
        )

        #
        # Team Leader
        #
        leader = project.get(
            "leader_Assignee"
        )

        if leader:
            index = self.project_leader_input.findText(
                leader
            )

            if index >= 0:
                self.project_leader_input.setCurrentIndex(
                    index
                )
        else:
            self.project_leader_input.setCurrentIndex(0)

        #
        # Due Date
        #
        due = project.get("due")

        if isinstance(due, datetime):
            self.due_input.setDate(
                QDate(
                    due.year,
                    due.month,
                    due.day
                )
            )

        #
        # Assignees
        #
        self.clear_assignees()

        assignees = project.get(
            "assignee"
        )

        # Backward compatibility
        if isinstance(
            assignees,
            str
        ):
            assignees = [assignees]

        if assignees:
            for person in assignees:
                self.add_assignee(person)
        else:
            self.add_assignee()

        self.validate_form()

    #
    # Save Changes
    #

    def submit(self):

        if self.project is None:
            return

        title = self.title_input.text().strip()

        if not title:
            return

        assignees = []

        for combo in self.assignee_widgets:
            person = combo.currentText()

            if person != "Unassigned":
                assignees.append(person)

        # Remove duplicates
        assignees = list(
            dict.fromkeys(assignees)
        )

        project_leader = (
            self.project_leader_input.currentText()
        )

        due = datetime.combine(
            self.due_input.date().toPyDate(),
            time.min
        )

        #
        # Update existing project
        #
        self.project["name"] = title

        self.project["notes"] = (
            self.notes_input.toPlainText()
            .strip()
        )

        self.project["leader_Assignee"] = (
            None
            if project_leader == "Unassigned"
            else project_leader
        )

        self.project["assignee"] = (
            assignees
            if assignees
            else None
        )

        self.project["due"] = due

        self.hide()

    def set_user(self, user: str) -> None:
        self.current_user = (
            user or state.get_user()
        )
        self.header.set_user(
            self.current_user
        )

    def validate_form(self):

        self.submit_btn.setEnabled(
            bool(
                self.title_input.text()
                .strip()
            )
        )

    def browse_for_document(self):

        file_path, _ = (
            QFileDialog.getOpenFileName(
                self,
                "Select Document",
                "",
                "All Files (*)"
            )
        )

        if file_path:
            self.docs_input.setText(
                file_path
            )

    def clicked_back_btn(self):
        self.hide()


if __name__ == "__main__":

    signal.signal(
        signal.SIGINT,
        signal.SIG_DFL
    )

    app = QApplication(sys.argv)

    window = MainWindow()

    #
    # Example:
    #
    sample_project = {
        "name": "Website Refresh",
        "notes": "Update landing page copy.",
        "leader_Assignee": "Charles",
        "assignee": [
            "Louis",
            "Tobi"
        ],
        "due": datetime(
            2026,
            12,
            20
        ),
    }

    window.load_project(
        sample_project
    )

    window.show()

    sys.exit(app.exec())