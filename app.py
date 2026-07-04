from bot import create_interface
from config import GRADIO_SERVER_NAME, GRADIO_SERVER_PORT, GRADIO_SHARE, GRADIO_DEBUG, GRADIO_AUTH

if __name__ == "__main__":
    create_interface().launch(
        server_name=GRADIO_SERVER_NAME,
        server_port=GRADIO_SERVER_PORT,
        share=GRADIO_SHARE,
        debug=GRADIO_DEBUG,
        auth=GRADIO_AUTH,
    )
