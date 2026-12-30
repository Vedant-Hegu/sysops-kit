"""SysOps Kit Textual dashboard entry point."""
from textual.app import App
from app.screens.dashboard import DashboardScreen


class SysOpsKitApp(App):
    TITLE = "SYSOPS KIT"
    SUB_TITLE = "SYSTEM OPERATIONS CENTER"

    CSS = """
    Screen { background: #000000; }
    Header { background: #080808; color: #9fd3ff; }
    Footer { background: #080808; }
    """

    def on_mount(self) -> None:
        self.push_screen(DashboardScreen())


if __name__ == "__main__":
    SysOpsKitApp().run()
