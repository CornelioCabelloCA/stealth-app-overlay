import io
import google.generativeai as genai
from PIL import Image

def test_native_bytes():
    try:
        # Create a dummy image
        img = Image.new('RGB', (100, 100), color='blue')
        buf = io.BytesIO()
        img.save(buf, format='JPEG')
        image_bytes = buf.getvalue()

        model = genai.GenerativeModel('gemini-2.5-flash')
        
        # Test if genai accepts dictionary format natively without auth error crash 
        content = [
            "Test prompt",
            {"mime_type": "image/jpeg", "data": image_bytes}
        ]
        
        # It's expected to raise a Google API key failure here, NOT a PIL/type error
        print("Sending to genai...")
        model.generate_content(content)
    except Exception as e:
        print(f"Exception: {type(e).__name__} - {e}")

if __name__ == "__main__":
    test_native_bytes()
