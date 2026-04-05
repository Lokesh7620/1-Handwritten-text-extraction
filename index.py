from app import app

# This is the entry point for Vercel
# Vercel's Python runtime will look for an 'app' object in this file.
if __name__ == "__main__":
    app.run()

# Simple Health Check for Vercel diagnostic
@app.route('/health')
def health_check():
    return {"status": "success", "message": "Python app is running on Vercel"}
