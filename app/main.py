from textual.app import App
from app.screens.dashboard import DashboardScreen


class SysOpsApp(App):

    TITLE = "SYSOPS KIT"
    SUB_TITLE = "SYSTEM OPERATIONS CENTER"

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("r", "refresh", "Refresh"),
    ]

    def on_mount(self):
        self.push_screen(DashboardScreen())

    def action_refresh(self):
        screen = self.screen

        if hasattr(screen, "refresh_dashboard"):
            screen.refresh_dashboard()


if __name__ == "__main__":
    SysOpsApp().run()
