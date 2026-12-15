from sqlalchemy import select
from textual import work
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Button, DataTable, Static
import vlc

from database import async_session
from models import RadioMessages


class AudioPlayer(Vertical):
    def __init__(self) -> None:
        super().__init__()
        self.audio_url: str | None = None
        self.file_urls: dict[str, RadioMessages] = {}
        self.instance = vlc.Instance(
            "--no-video",
            "--http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "--http-referrer=https://openmhz.com",
        )
        self.player = self.instance.media_player_new()

    def compose(self) -> ComposeResult:
        yield Button("Play latest", id="grab_btn", variant="primary")
        yield Static("", id="audio_message")
        yield Static("", id="transcript")

        with Vertical():
            yield DataTable(cursor_type="row")

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "grab_btn":
            async with async_session() as session:
                stmt = select(RadioMessages).order_by(RadioMessages.time_occured.desc())
                result = await session.execute(stmt)
                messages = result.scalars().all()

            label = self.query_one("#audio_message", Static)
            transcript = self.query_one("#transcript", Static)

            if messages:
                self.file_urls.clear()
                table = self.query_one(DataTable)
                table.clear(columns=True)
                table.add_column("Transcript", width=100)
                table.add_column("Time", width=10)
                table.add_column("State", width=10)
                table.add_column("City", width=10)

                for row in messages:
                    row_id = str(row.uuid)
                    self.file_urls[row_id] = row
                    table.add_row(
                        row.transcript,
                        row.ingested_at,
                        row.city,
                        row.state,
                        key=row_id,
                    )
            else:
                label.update("No radio messages found.")

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        if event.row_key.value is None:
            return

        record = self.file_urls.get(event.row_key.value)
        if record:
            self.query_one("#transcript", Static).update(record.transcript)
            self.query_one("#audio_message", Static).update(f"Playing audio.")
            self.audio_url = record.file_url
            self.play_audio(self.audio_url)

    @work(exclusive=True, thread=True)
    def play_audio(self, source: str) -> None:
        media = self.instance.media_new(source)
        self.player.set_media(media)
        self.player.play()

    def on_unmount(self) -> None:
        self.player.stop()
        self.player.release()
        self.instance.release()
