# Troubleshooting: Streamlit Not Working

## 🔍 Quick Diagnosis

### Check 1: Is Streamlit installed?
```bash
pip list | grep streamlit
```

### Check 2: Is the backend running?
```bash
curl http://localhost:8000/health
```

### Check 3: Try starting Streamlit manually
```bash
cd /Users/apple/Documents/MedicalAI
source venv/bin/activate
streamlit run frontend/app.py
```

## 🚀 Easy Start (Recommended)

Use the start script:
```bash
./start.sh
```

This will:
1. Check virtual environment
2. Start backend if not running
3. Start Streamlit frontend

## 🐛 Common Issues & Fixes

### Issue 1: "Module not found" errors
**Fix**: Make sure you're in the project root and virtual environment is activated
```bash
cd /Users/apple/Documents/MedicalAI
source venv/bin/activate
```

### Issue 2: Port 8501 already in use
**Fix**: Use a different port
```bash
streamlit run frontend/app.py --server.port 8502
```

### Issue 3: Backend connection errors
**Fix**: Start backend first
```bash
# Terminal 1: Backend
uvicorn backend.main:app --reload

# Terminal 2: Frontend (wait for backend to start)
streamlit run frontend/app.py
```

### Issue 4: Import errors in frontend
**Fix**: Check Python path
```bash
# Make sure you're running from project root
cd /Users/apple/Documents/MedicalAI
python -m streamlit run frontend/app.py
```

## 📝 Step-by-Step Start

### Terminal 1: Backend
```bash
cd /Users/apple/Documents/MedicalAI
source venv/bin/activate
uvicorn backend.main:app --reload
```
Wait for: `Uvicorn running on http://127.0.0.1:8000`

### Terminal 2: Frontend
```bash
cd /Users/apple/Documents/MedicalAI
source venv/bin/activate
streamlit run frontend/app.py
```
Wait for: `You can now view your Streamlit app in your browser.`

### Then open browser:
- Frontend: http://localhost:8501
- Backend API: http://localhost:8000

## 🔧 Manual Debug

### Test Streamlit installation
```bash
python -c "import streamlit; print(streamlit.__version__)"
```

### Test frontend file
```bash
python -c "import sys; sys.path.insert(0, '.'); exec(open('frontend/app.py').read())"
```

### Check what's running on port 8501
```bash
lsof -i :8501
```

### Kill process on port 8501 (if needed)
```bash
lsof -ti:8501 | xargs kill -9
```

## ✅ Verification Checklist

- [ ] Virtual environment activated (`source venv/bin/activate`)
- [ ] In project root directory (`/Users/apple/Documents/MedicalAI`)
- [ ] Backend running (`curl http://localhost:8000/health` works)
- [ ] Streamlit installed (`pip list | grep streamlit`)
- [ ] No port conflicts (`lsof -i :8501` shows nothing or expected process)
- [ ] Python path correct (running from project root)

## 🎯 Quick Test

Run this to test everything:
```bash
cd /Users/apple/Documents/MedicalAI
source venv/bin/activate

# Test 1: Backend
echo "Testing backend..."
uvicorn backend.main:app --reload &
sleep 5
curl http://localhost:8000/health
pkill -f "uvicorn backend.main"

# Test 2: Frontend
echo "Testing frontend..."
python -c "import streamlit; print('Streamlit OK')"
python -c "import sys; sys.path.insert(0, '.'); exec(open('frontend/app.py').read().split('if __name__')[0])"
```

## 💡 Still Not Working?

1. **Check error messages** - Look at terminal output for specific errors
2. **Check browser console** - Open browser dev tools (F12) and check console
3. **Try different port** - Use `--server.port 8502`
4. **Check firewall** - Make sure localhost isn't blocked
5. **Restart terminal** - Sometimes environment variables need refresh

---

**Run this command and share the output:**
```bash
cd /Users/apple/Documents/MedicalAI && source venv/bin/activate && streamlit run frontend/app.py 2>&1 | head -30
```

