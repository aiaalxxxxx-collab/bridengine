"""
BOSS 9: WIDGET SYSTEM — UI Компоненты.
Декларативный UI: Container, Button, TextField, ListView, Dialog.
"""
from .base import Widget, WidgetState
from .containers import Row, Column, Stack, ScrollView, Padding, Center, Expanded
from .controls import Button, TextField, Switch, Checkbox, Slider, ProgressBar
from .lists import ListView, ListItem
from .dialogs import Dialog, BottomSheet, Snackbar, Tooltip
from .navigation import NavigationBar, Sidebar, TabBar

__all__ = [
    "Widget", "WidgetState",
    "Row", "Column", "Stack", "ScrollView", "Padding", "Center", "Expanded",
    "Button", "TextField", "Switch", "Checkbox", "Slider", "ProgressBar",
    "ListView", "ListItem",
    "Dialog", "BottomSheet", "Snackbar", "Tooltip",
    "NavigationBar", "Sidebar", "TabBar",
]
