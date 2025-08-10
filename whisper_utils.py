import io
import tempfile
import subprocess
import whisper

# Load Whisper model (can be changed to "base", "small", etc. as needed)
model = whisper.load_model("base")

def webm_to_wav_bytes(webm_bytes: bytes) -> bytes:
    """
    Convert WebM audio binary data to WAV byte array
    """
    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as temp_webm:
        temp_webm.write(webm_bytes)
        temp_webm.flush()

        temp_wav_path = temp_webm.name.replace(".webm", ".wav")

        # Convert using ffmpeg
        subprocess.run([
            "ffmpeg", "-y", "-i", temp_webm.name,
            "-ar", "16000", "-ac", "1",
            temp_wav_path
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        with open(temp_wav_path, "rb") as wav_file:
            wav_bytes = wav_file.read()

    return wav_bytes


def transcribe_wav_bytes(wav_bytes: bytes, language: str = "ja") -> str:
    """
    Transcribe a WAV byte array and return the text
    """
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_wav:
        temp_wav.write(wav_bytes)
        temp_wav.flush()

        result = model.transcribe(temp_wav.name, language=language)
        return result["text"]
