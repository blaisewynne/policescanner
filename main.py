from textual.app import App, ComposeResult
from textual.widgets import Header, Static
from database import engine, Base
from widgets import AudioPlayer

class PoliceScanner(App):
    def __init__(self) -> None:
        super().__init__()

    def compose(self) -> ComposeResult:
        yield AudioPlayer()

    async def on_mount(self) -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def on_unmount(self) -> None:
        await engine.dispose()
    
if __name__ == "__main__":
    PoliceScanner().run()
