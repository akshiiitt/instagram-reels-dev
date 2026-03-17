# Instagram Automation - SIMPLE GUIDE

## What You Have

- ✅ Python script that uploads videos (works manually)
- ✅ 9 videos ready in `to_post/` folder
- ✅ Instagram login working

## What We're Doing

Using n8n to automatically run your Python script at scheduled times.

## Why We Need API Server

n8n cannot run Python directly (security). So we created a tiny API server that n8n calls, which then runs your Python script.

Think of it like: **n8n → API → Your Python Script → Instagram**

---

## Setup (Do Once)

### Step 1: Start the API Server

```bash
./START_EVERYTHING.sh
```

### Step 2: Open n8n

Open in browser: http://localhost:5678

First time? Create any email/password (stored locally).

### Step 3: Import Workflows

In n8n:

1. Click "Workflows" (left sidebar)
2. Click "Import from File"
3. Select `n8n_workflows/ig_schedule_generator.json`
4. Click "Import from File" again
5. Select `n8n_workflows/ig_post_checker.json`

### Step 4: Test Workflows

**Test Workflow 1:**

1. Open "IG - 1. Daily Schedule Generator"
2. Click "Execute Workflow" (top right button)
3. Should see green checkmarks ✅

**Test Workflow 2:**

1. Open "IG - 2. Post Checker (Every 5 Min)"
2. Click "Execute Workflow"
3. Should see green checkmarks ✅

### Step 5: Activate Workflows

For each workflow:

1. Click the toggle switch at top (OFF → ON)
2. It should turn green

**Done!** The system is now automated.

---

## How It Works

### Daily at 9:45 AM:

- Generates 12-15 random posting times between 10 AM - 8 PM
- Saves to `schedule.json`

### Every 5 Minutes:

- Checks if current time matches a scheduled time
- If yes → uploads next video from `to_post/`
- Moves uploaded video to `posted/`

---

## Today's Schedule

Your videos will post at these times:

```
11:35, 12:55, 13:20, 13:55, 14:35, 15:40, 16:40, 17:10, 17:40, 18:05, 18:30, 19:45
```

Next post: **11:35** (about 10 minutes from now)

---

## Monitor System

### Watch uploads happen:

```bash
tail -f logs/upload.log
```

### Check schedule:

```bash
cat schedule.json
```

### Check how many videos left:

```bash
ls to_post/*.mp4 | wc -l
```

---

## Stop Everything

```bash
./STOP_EVERYTHING.sh
```

---

## Troubleshooting

### Nothing happens at scheduled time?

1. Check workflows are activated (toggle ON in n8n)
2. Check API is running: `curl http://127.0.0.1:5555/health`
3. Check n8n is open: http://localhost:5678

### Want to test upload NOW?

```bash
python3 scripts/upload_reel.py
```

### Need to regenerate schedule?

```bash
python3 scripts/generate_schedule.py
```

---

## That's It!

Just keep:

1. API server running (`./START_EVERYTHING.sh`)
2. n8n open (http://localhost:5678)
3. Both workflows activated (toggle ON)
4. Videos in `to_post/` folder

The system handles everything else automatically.
