trip_planner/config.env
```
OPENAI_API_KEY=your key
OPENAI_MODEL=gpt-5.4  
OPENAI_BASE_URL=base_url
  
AMAP_API_KEY=your AMAP_key
AMAP_BASE_URL=https://restapi.amap.com  
  
LLM_TEMPERATURE=0.2  
LLM_TIMEOUT=60
```

trip_planner_fronted/src/components/MapView.vue
```
AMapInstance = await AMapLoader.load({  
  key: "your AMAP_js_key",  
  version: "2.0"  
});
```


make sure stat trip_planner and trip_planner_fronted meanwhile.
```
agent\trip_planner> uvicorn app.main:app --reload
#open http://127.0.0.1:8000/docs

agent\trip_planner_fronted> npm install
agent\trip_planner_fronted> npm run dev
```