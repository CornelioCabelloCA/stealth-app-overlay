import io
import time
import threading
from PIL import Image

def worker_func(image):
    try:
        # Simulate genai generating content which reads the image
        # This will trigger the lazy load
        time.sleep(0.1)
        image.load()
        print("Image loaded successfully")
    except Exception as e:
        print(f"Error loading image: {e}")

def run_stress_test():
    # Create a dummy image
    img = Image.new('RGB', (100, 100), color = 'red')
    buf = io.BytesIO()
    img.save(buf, format='JPEG')
    img_bytes = buf.getvalue()

    print("Running stress test with 100 iterations...")
    for i in range(100):
        # The bug: we pass Image.open(io.BytesIO(...)) without keeping the BytesIO reference
        pil_img = Image.open(io.BytesIO(img_bytes))
        
        # Start a thread to use the image
        t = threading.Thread(target=worker_func, args=(pil_img,))
        t.start()
        
        # In the main thread, we don't hold the BytesIO reference, so it might be garbage collected
        # Force garbage collection to increase chances of failure
        import gc
        gc.collect()

        t.join()

if __name__ == "__main__":
    run_stress_test()
