"""Flet chat interface for Quick Chat."""

import threading
import os
from pathlib import Path

import backend as API
import flet as ft



APP = "#FB0000FF"
BACKGROUND = "#3F5390"
SURFACE = "#072FA8"
SURFACE_ALT = "#666F8C"
TEXT = "#FAFAFA"
MUTED = "#000A23"


def main(page: ft.Page):
    closing = threading.Event()
    request_active = threading.Event()
    request_cancelled = threading.Event()

    page.title = "Quick Chat"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = BACKGROUND
    page.padding = 0
    page.window_min_width = 760
    page.window_min_height = 560

    def select_model_from_dropdown(event):
        API.select_model(event.control.value)
        model_settings_input.value = getattr(API, "model", event.control.value)
        page.update()

    model_dropdown = ft.Dropdown(
        value="Select a model",
        options=[ft.dropdown.Option("Select a model")],
        on_select=select_model_from_dropdown,
        width=230,
        filled=True,
        bgcolor=SURFACE_ALT,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color="#303545")),
        label_style=ft.TextStyle(color=MUTED),
        text_style=ft.TextStyle(color=TEXT),
    )

    messages = ft.ListView(
        expand=True,
        spacing=18,
        padding=ft.Padding(left=28, top=24, right=28, bottom=24),
        scroll=ft.ScrollMode.AUTO,
        auto_scroll=True,
    )

    message_input = ft.TextField(
        hint_text="Message your model...",
        multiline=True,
        min_lines=1,
        max_lines=5,
        expand=True,
        shift_enter=True,
        on_submit=lambda event: send_message(event),
        filled=True,
        bgcolor=SURFACE_ALT,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color="#303545")),
        text_style=ft.TextStyle(color=TEXT),
        hint_style=ft.TextStyle(color=MUTED),
        content_padding=ft.Padding(left=16, top=12, right=16, bottom=12),
    )

    def close_app(_=None):
        """Stop accepting work and close the backend HTTP client."""
        closing.set()
        message_input.disabled = True
        client = getattr(API, "client", None)
        if client is not None:
            try:
                client.close()
            except Exception:
                pass

    page.on_close = close_app
    page.on_disconnect = close_app

    def add_message(text: str, from_user: bool):
        if closing.is_set():
            return
        alignment = ft.MainAxisAlignment.END if from_user else ft.MainAxisAlignment.START

        image_content = None
        image_marker = None
        for marker in ("__IMAGE_URL__:", "__IMAGE_DATA__:"):
            if marker in text:
                image_marker = marker
                break

        if image_marker:
            description, image_value = text.split(image_marker, 1)
            image_source = image_value.strip()
            if image_marker == "__IMAGE_DATA__:":
                image_source = f"data:image/png;base64,{image_source}"
            image_controls = []
            if description.strip():
                image_controls.append(ft.Text(description.strip(), color=TEXT, size=15, selectable=True))
            image_controls.append(ft.Image(src=image_source, width=600))
            image_content = ft.Column(controls=image_controls, spacing=8)

        messages.controls.append(
            ft.Row(
                controls=[
                    ft.Container(
                        content=image_content or ft.Text(text, color=TEXT, size=15, selectable=True),
                        bgcolor=APP if from_user else SURFACE,
                        border_radius=ft.BorderRadius(
                            top_left=14,
                            top_right=14,
                            bottom_left=14,
                            bottom_right=14,
                        ),
                        padding=ft.Padding(left=16, top=12, right=16, bottom=12),
                        max_width=650,
                    )
                ],
                alignment=alignment,
            )
        )
        page.update()
        messages.scroll_to(offset=-1, duration=200)

    def send_message(_=None):
        if closing.is_set() or request_active.is_set():
            return
        text = (message_input.value or "").strip()
        if not text:
            return

        request_active.set()
        request_cancelled.clear()
        add_message(text, from_user=True)
        message_input.value = ""
        message_input.disabled = True
        cancel_button.visible = True
        page.update()

        def request_response():
            try:
                response = API.genarate_resopnse_with_exit(text)
                if not request_cancelled.is_set() and not closing.is_set():
                    add_message(str(response).strip(), from_user=False)
            except Exception as error:
                if not request_cancelled.is_set() and not closing.is_set():
                    add_message(f"Backend error: {error}", from_user=False)
            finally:
                request_active.clear()
                if not closing.is_set():
                    message_input.disabled = False
                    cancel_button.visible = False
                    page.update()

        # A daemon thread lets the process exit immediately when the window
        # closes, even if the provider is still processing the request.
        threading.Thread(target=request_response, daemon=True).start()

    def cancel_response(_=None):
        if not request_active.is_set():
            return

        request_cancelled.set()
        request_active.clear()
        message_input.disabled = False
        cancel_button.visible = False
        add_message("Response cancelled.", from_user=False)
        page.update()

    def clear_chat(_=None):
        messages.controls.clear()
        messages.controls.append(welcome_view)
        page.update()

    def refresh_models(_=None):
        try:
            models = API.get_models()
        except Exception:
            # Keep the UI usable if the API is temporarily unavailable.
            models = []

        if models:
            model_dropdown.options = [ft.dropdown.Option(model) for model in models]
            selected_model = getattr(API, "model", None)
            model_dropdown.value = (
                selected_model if selected_model in models else models[0]
            )
            model_settings_input.value = model_dropdown.value
        else:
            model_dropdown.options = [ft.dropdown.Option("No models available")]
            model_dropdown.value = "No models available"
        page.update()

    base_url_input = ft.TextField(
        label="Base URL",
        value=os.getenv("BASE_URL", ""),
        width=520,
        filled=True,
        bgcolor=SURFACE_ALT,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color="#303545")),
    )
    stored_api_key = os.getenv("API_AUTH_TOKEN", "")
    api_key_input = ft.TextField(
        label="API key",
        value="",
        hint_text="Saved key is hidden; enter a new key to replace it",
        password=True,
        can_reveal_password=True,
        width=520,
        filled=True,
        bgcolor=SURFACE_ALT,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color="#303545")),
    )
    api_status = ft.Text("", color=MUTED, size=13)
    codex_model_input = ft.TextField(
        label="ChatGPT/Codex model ID",
        value="gpt-6.2-astra",
        width=520,
        filled=True,
        bgcolor=SURFACE_ALT,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color="#303545")),
    )
    model_settings_input = ft.TextField(
        label="Active text model ID",
        value=getattr(API, "model", ""),
        width=520,
        filled=True,
        bgcolor=SURFACE_ALT,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color="#303545")),
    )
    system_prompt_input = ft.TextField(
        label="System prompt",
        value=API.get_system_prompt(),
        multiline=True,
        min_lines=8,
        max_lines=16,
        width=700,
        filled=True,
        bgcolor=SURFACE_ALT,
        border=ft.OutlineInputBorder(side=ft.BorderSide(color="#303545")),
    )

    def save_model_settings(_=None):
        model_id = (model_settings_input.value or "").strip()
        if model_id:
            API.select_model(model_id)
        try:
            API.set_system_prompt(system_prompt_input.value or "")
            api_status.value = "Model and system-prompt settings saved."
        except Exception as error:
            api_status.value = f"Model settings failed: {error}"
        page.update()

    def save_api_settings(_=None):
        nonlocal stored_api_key
        base_url = (base_url_input.value or "").strip()
        entered_key = (api_key_input.value or "").strip()
        api_key = entered_key or stored_api_key
        if not base_url or not api_key:
            api_status.value = "Enter a Base URL and API key at least once."
            page.update()
            return

        try:
            API.configure_api(base_url, api_key)

            env_path = Path(".env")
            lines = env_path.read_text().splitlines() if env_path.exists() else []
            values = {"BASE_URL": base_url, "API_AUTH_TOKEN": api_key}
            updated = []
            seen = set()
            for line in lines:
                key = line.split("=", 1)[0].strip() if "=" in line else ""
                if key in values:
                    updated.append(f'{key}="{values[key]}"')
                    seen.add(key)
                else:
                    updated.append(line)
            for key, value in values.items():
                if key not in seen:
                    updated.append(f'{key}="{value}"')
            env_path.write_text("\n".join(updated) + "\n")

            stored_api_key = api_key
            api_key_input.value = ""
            api_status.value = "API settings saved and connected."
            refresh_models()
        except Exception as error:
            api_status.value = f"Connection failed: {error}"
            page.update()

    def use_codex_plan(_=None):
        model_id = (codex_model_input.value or "").strip()
        if not model_id:
            api_status.value = "Enter a ChatGPT/Codex model ID."
            page.update()
            return
        try:
            API.configure_codex_model(model_id)
            model_dropdown.options = [ft.dropdown.Option(model_id)]
            model_dropdown.value = model_id
            api_status.value = "Using ChatGPT/Codex OAuth. Run `codex login` first."
            page.update()
        except Exception as error:
            api_status.value = f"Codex setup failed: {error}"
            page.update()

    cancel_button = ft.IconButton(
        icon=ft.Icons.STOP_CIRCLE,
        tooltip="Cancel response",
        icon_color="#FF6B6B",
        visible=False,
        on_click=cancel_response,
    )

    welcome_view = ft.Column(
        controls=[
            ft.Icon(ft.Icons.CHAT_BUBBLE_OUTLINE, size=48, color=APP),
            ft.Text("Start a conversation", size=26, weight=ft.FontWeight.BOLD, color=TEXT),
            ft.Text("Choose a model and send a message to begin.", size=15, color=MUTED),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        expand=True,
        spacing=10,
    )
    messages.controls.append(welcome_view)

    chat_view = ft.Column(
            controls=[
                ft.Container(
                    content=ft.Row(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Icon(ft.Icons.SMART_TOY_OUTLINED, color=APP, size=28),
                                    ft.Text("Quick Chat", size=21, weight=ft.FontWeight.BOLD, color=TEXT),
                                ],
                                spacing=10,
                            ),
                            ft.Row(
                                controls=[
                                    model_dropdown,
                                    ft.IconButton(
                                        icon=ft.Icons.REFRESH,
                                        tooltip="Refresh models",
                                        icon_color=MUTED,
                                        on_click=refresh_models,
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE_OUTLINE,
                                        tooltip="Clear chat",
                                        icon_color=MUTED,
                                        on_click=clear_chat,
                                    ),
                                ],
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    padding=ft.Padding(left=24, top=16, right=24, bottom=16),
                    border=ft.Border(bottom=ft.BorderSide(1, "#282C38")),
                ),
                messages,
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    message_input,
                                    cancel_button,
                                    ft.IconButton(
                                        icon=ft.Icons.SEND_ROUNDED,
                                        tooltip="Send message",
                                        icon_color="white",
                                        bgcolor=APP,
                                        on_click=send_message,
                                    ),
                                ],
                                vertical_alignment=ft.CrossAxisAlignment.END,
                            ),
                            ft.Text(
                                "The agent can call image, audio, and video tools automatically.",
                                size=11,
                                color=MUTED,
                            ),
                        ],
                        spacing=6,
                    ),
                    padding=ft.Padding(left=24, top=12, right=24, bottom=20),
                ),
            ],
            expand=True,
        )

    settings_view = ft.Container(
        content=ft.Column(
            controls=[
                ft.Text("API settings", size=24, weight=ft.FontWeight.BOLD, color=TEXT),
                ft.Text(
                    "Your key is masked in the UI and saved locally in .env.",
                    color=MUTED,
                    size=14,
                ),
                base_url_input,
                api_key_input,
                ft.TextButton("Save and connect", icon=ft.Icons.SAVE, on_click=save_api_settings),
                ft.Divider(color="#303545"),
                ft.Text(
                    "ChatGPT/Codex plan access uses PydanticAI OAuth. Run `codex login` in Terminal first.",
                    color=MUTED,
                    size=14,
                ),
                codex_model_input,
                ft.TextButton("Use ChatGPT/Codex plan", icon=ft.Icons.LOGIN, on_click=use_codex_plan),
                api_status,
            ],
            spacing=16,
        ),
        padding=ft.Padding(left=32, top=28, right=32, bottom=28),
    )

    model_settings_view = ft.Container(
        content=ft.Column(
            controls=[
                ft.Text("Model settings", size=24, weight=ft.FontWeight.BOLD, color=TEXT),
                ft.Text(
                    "Choose the text model and customize the instructions used by the agent.",
                    color=MUTED,
                    size=14,
                ),
                model_settings_input,
                system_prompt_input,
                ft.TextButton("Save model settings", icon=ft.Icons.SAVE, on_click=save_model_settings),
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
        ),
        padding=ft.Padding(left=32, top=28, right=32, bottom=28),
    )

    def on_tab_change(_):
        # Never leave a usable API key in the visible settings control.
        api_key_input.value = ""
        page.update()

    page.add(
        ft.Tabs(
            length=3,
            expand=True,
            on_change=on_tab_change,
            content=ft.Column(
                controls=[
                    ft.TabBar(
                        tabs=[
                            ft.Tab(label="Chat"),
                            ft.Tab(label="API settings", icon=ft.Icons.SETTINGS),
                            ft.Tab(label="Model settings", icon=ft.Icons.TUNE),
                        ],
                        label_color=APP,
                        unselected_label_color=MUTED,
                        indicator_color=APP,
                    ),
                    ft.TabBarView(
                        controls=[chat_view, settings_view, model_settings_view],
                        expand=True,
                    ),
                ],
                expand=True,
            ),
        )
    )

    # Load the available backend models when the UI opens.
    refresh_models()


if __name__ == "__main__":
    ft.run(main)

