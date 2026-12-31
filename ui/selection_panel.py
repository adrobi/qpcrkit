"""The panel under the plate: what the selected wells hold, and the fields to change it."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QFormLayout, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from i18n import tr
from qpcr_core.models import ROLES, Project, Run


class SelectionPanel(QWidget):
    apply_requested = Signal()
    series_requested = Signal()
    exclude_requested = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.label = QLabel()
        self.label.setWordWrap(True)
        self.label.setObjectName("dim")
        self.target_edit = QLineEdit()
        self.sample_edit = QLineEdit()
        self.group_edit = QLineEdit()
        self.quantity_edit = QLineEdit()
        self.role_combo = QComboBox()
        self.role_combo.addItem(tr("ui.role_keep"), None)  # leave roles unchanged
        for role in ROLES:
            self.role_combo.addItem(tr(f"ui.role.{role}"), role)
        self.apply_button = QPushButton(tr("ui.apply"))
        self.apply_button.setObjectName("primaryBtn")
        self.series_button = QPushButton(tr("ui.series"))
        self.exclude_button = QPushButton(tr("ui.exclude"))
        self.include_button = QPushButton(tr("ui.include"))

        self.setObjectName("selectionPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 7, 10, 10)
        layout.setSpacing(7)
        header = QHBoxLayout()
        header.addWidget(self.label, 1)
        for button in (self.exclude_button, self.include_button):
            button.setObjectName("wellAction")
            header.addWidget(button)
        layout.addLayout(header)

        fields = QGridLayout()
        fields.setHorizontalSpacing(6)
        fields.setVerticalSpacing(3)
        for column, (edit, key) in enumerate((
            (self.target_edit, "ui.target"),
            (self.sample_edit, "ui.col.sample"),
            (self.group_edit, "ui.col.group"),
            (self.quantity_edit, "ui.col.quantity"),
        )):
            caption = QLabel(tr(key))
            caption.setObjectName("fieldCaption")
            caption.setBuddy(edit)
            edit.setAccessibleName(caption.text())
            fields.addWidget(caption, 0, column)
            fields.addWidget(edit, 1, column)
            fields.setColumnStretch(column, 1)
        layout.addLayout(fields)
        actions = QHBoxLayout()
        actions.addStretch(1)
        actions.addWidget(self.series_button)
        actions.addWidget(self.apply_button)
        row = QFormLayout()
        row.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        row.addRow(self.role_combo, actions)
        layout.addLayout(row)

        self.apply_button.clicked.connect(lambda: self.apply_requested.emit())
        self.series_button.clicked.connect(lambda: self.series_requested.emit())
        self.exclude_button.clicked.connect(lambda: self.exclude_requested.emit(True))
        self.include_button.clicked.connect(lambda: self.exclude_requested.emit(False))
        for edit in (self.target_edit, self.sample_edit, self.group_edit, self.quantity_edit):
            edit.returnPressed.connect(lambda: self.apply_requested.emit())
        self.set_selection(None, None, [])

    def _fields(self) -> tuple[QWidget, ...]:
        return (
            self.target_edit, self.sample_edit, self.group_edit, self.quantity_edit, self.role_combo,
            self.apply_button, self.series_button, self.exclude_button, self.include_button,
        )

    def set_selection(self, project: Project | None, run: Run | None, coords: list[str]) -> None:
        """Show what the wells hold as placeholders. Typed text stays: it may be meant for the next selection."""
        active = bool(project and run and coords)
        for widget in self._fields():
            widget.setEnabled(active)
        self.label.setText(tr("ui.selection", n=len(coords)) if active else tr("ui.select_wells"))
        wells = [run.wells[c] for c in coords if c in run.wells] if active else []
        rxns = [r for w in wells for r in w.reactions]
        samples = [w.sample or "" for w in wells]
        groups = [
            (project.samples[w.sample].group or "") if w.sample and w.sample in project.samples else ""
            for w in wells
        ]
        quantities = [f"{r.quantity:g}" if r.quantity is not None else "" for r in rxns]
        for edit, values, name in (
            (self.target_edit, [r.target for r in rxns], "ui.target"),
            (self.sample_edit, samples, "ui.col.sample"),
            (self.group_edit, groups, "ui.col.group"),
            (self.quantity_edit, quantities, "ui.col.quantity"),
        ):
            empty = "—" if edit is self.quantity_edit else tr(name)
            edit.setPlaceholderText(self._summary(values, empty))

    @staticmethod
    def _summary(values: list[str], empty: str) -> str:
        distinct = set(values)
        if len(distinct) > 1:
            return tr("ui.mixed")
        return next(iter(distinct)) if distinct and next(iter(distinct)) else empty

    def clear_fields(self) -> None:
        for edit in (self.target_edit, self.sample_edit, self.group_edit, self.quantity_edit):
            edit.clear()
        self.role_combo.setCurrentIndex(0)
