<template>
  <div class="map-wrapper">
    <div class="map-container" ref="mapRef"></div>
    <div v-if="loadError" class="map-error">
      地图加载失败：{{ loadError }}
    </div>

    <div class="map-meta" v-if="routeInfo">
      <p><strong>路线起点：</strong>{{ routeInfo.origin }}</p>
      <p><strong>路线终点：</strong>{{ routeInfo.destination }}</p>
      <p><strong>距离：</strong>{{ routeInfo.distance_meters ?? "-" }} 米</p>
      <p><strong>耗时：</strong>{{ routeInfo.duration_seconds ?? "-" }} 秒</p>
      <p><strong>打车估价：</strong>{{ displayMoney(routeInfo.taxi_cost_estimate) }}</p>
      <p><strong>起点坐标：</strong>{{ routeInfo.origin_location || "-" }}</p>
      <p><strong>终点坐标：</strong>{{ routeInfo.destination_location || "-" }}</p>
    </div>
  </div>
</template>

<script setup>
import {onMounted, onBeforeUnmount, ref, watch, nextTick} from "vue";
import AMapLoader from "@amap/amap-jsapi-loader";

const props = defineProps({
  mapData: {
    type: Object,
    default: null
  },
  routeInfo: {
    type: Object,
    default: null
  }
});

const mapRef = ref(null);
const loadError = ref("");

let AMapInstance = null;
let map = null;
let markers = [];

function displayMoney(value) {
  if (value === null || value === undefined || value === "") return "-";
  const num = Number(value);
  return Number.isNaN(num) ? String(value) : `¥${num.toFixed(2)}`;
}

function parseLngLat(location) {
  if (!location || typeof location !== "string" || !location.includes(",")) {
    return null;
  }
  const [lng, lat] = location.split(",").map(Number);
  if (Number.isNaN(lng) || Number.isNaN(lat)) return null;
  return [lng, lat];
}

function clearMarkers() {
  if (!map || !markers.length) return;
  map.remove(markers);
  markers = [];
}

function renderMarkers() {
  if (!map || !AMapInstance) return;

  clearMarkers();

  const markerPoints = props.mapData?.markers || [];
  const newMarkers = [];

  markerPoints.forEach((item) => {
    const lnglat = parseLngLat(item.location);
    if (!lnglat) return;

    const marker = new AMapInstance.Marker({
      position: lnglat,
      title: item.name
    });

    newMarkers.push(marker);
  });

  if (newMarkers.length > 0) {
    map.add(newMarkers);
    markers = newMarkers;
    map.setFitView(newMarkers, false, [60, 60, 60, 60]);
  }
}

async function initMap() {
  try {
    loadError.value = "";

    if (!mapRef.value) {
      loadError.value = "地图容器不存在";
      return;
    }

    const center = parseLngLat(props.mapData?.center);
    if (!center) {
      loadError.value = "地图中心点无效，请检查 map_data.center";
      console.warn("mapData.center 无效：", props.mapData?.center);
      return;
    }

    AMapInstance = await AMapLoader.load({
      key: "your_AMAP_js_key",
      version: "2.0"
    });

    map = new AMapInstance.Map(mapRef.value, {
      zoom: 11,
      center,
      resizeEnable: true
    });

    renderMarkers();

    console.log("高德地图初始化成功", {
      center: props.mapData?.center,
      markers: props.mapData?.markers
    });
  } catch (err) {
    console.error("地图初始化失败：", err);
    loadError.value = err?.message || String(err);
  }
}

async function refreshMap() {
  if (!props.mapData?.center) return;

  const center = parseLngLat(props.mapData.center);
  if (!center) {
    console.warn("刷新地图失败，center 无效：", props.mapData.center);
    return;
  }

  if (!map) {
    await nextTick();
    await initMap();
    return;
  }

  map.setCenter(center);
  renderMarkers();
}

watch(
    () => props.mapData,
    async () => {
      await refreshMap();
    },
    {deep: true}
);

onMounted(async () => {
  await nextTick();
  await initMap();
});

onBeforeUnmount(() => {
  if (map) {
    map.destroy();
    map = null;
  }
  markers = [];
});
</script>

<style scoped>
.map-wrapper {
  display: grid;
  gap: 12px;
}

.map-container {
  width: 100%;
  height: 360px;
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid #e8eef7;
  background: #f3f4f6;
}

.map-meta {
  background: #f8fbff;
  border: 1px solid #e8eef7;
  border-radius: 12px;
  padding: 12px;
}

.map-meta p {
  margin: 6px 0;
}

.map-error {
  color: #dc2626;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 10px;
  padding: 10px 12px;
}
</style>