<template>
  <div class="app-shell">
    <aside class="chat-panel">
      <div class="chat-header">
        <h1>对话式智能旅行助手</h1>
        <p>直接用自然语言说出你的需求，我会自动规划和重规划行程。</p>
      </div>

      <div class="chat-body" ref="chatBodyRef">
        <div
            v-for="(msg, idx) in messages"
            :key="idx"
            class="message-row"
            :class="msg.role"
        >
          <div class="avatar">
            {{ msg.role === "user" ? "你" : "旅" }}
          </div>
          <div class="bubble">
            <div class="bubble-role">
              {{ msg.role === "user" ? "用户" : "旅行助手" }}
            </div>
            <div class="bubble-content">{{ msg.content }}</div>
          </div>
        </div>

        <div v-if="loading" class="message-row assistant">
          <div class="avatar">旅</div>
          <div class="bubble">
            <div class="bubble-role">旅行助手</div>
            <div class="bubble-content">正在分析需求并生成结果...</div>
          </div>
        </div>
      </div>

      <div class="chat-footer">
        <div class="quick-actions">
          <button class="ghost" @click="fillDemo1">杭州示例</button>
          <button class="ghost" @click="fillDemo2">上海示例</button>
          <button class="ghost" @click="fillDemo3">重规划示例</button>
          <button class="ghost" @click="resetAll">清空会话</button>
        </div>

        <div class="input-box">
          <textarea
              v-model="inputMessage"
              rows="4"
              placeholder="例如：我想去杭州玩3天，预算2500，想看自然风景和人文景点，住舒适型酒店"
              @keydown.enter.exact.prevent="sendMessage"
          />
          <div class="input-actions">
            <span class="hint">Enter 发送，Shift+Enter 换行</span>
            <button :disabled="loading || !inputMessage.trim()" @click="sendMessage">
              {{ loading ? "发送中..." : "发送" }}
            </button>
          </div>
        </div>

        <p v-if="error" class="error">{{ error }}</p>
      </div>
    </aside>

    <main class="result-panel">
      <section class="card summary-card" v-if="plan">
        <div class="card-header">
          <h2>当前旅行计划</h2>
          <div class="header-actions">
            <span class="intent-tag" v-if="lastMeta">
              {{ lastMeta.intent === "replan" ? "重规划" : "新规划" }}
            </span>
            <button class="ghost" @click="copyPlan">复制结果 JSON</button>
          </div>
        </div>

        <div class="summary-grid">
          <div class="info-item">
            <span>目的地</span>
            <strong>{{ plan.summary.destination }}</strong>
          </div>
          <div class="info-item">
            <span>天数</span>
            <strong>{{ plan.summary.days }}</strong>
          </div>
          <div class="info-item">
            <span>预算</span>
            <strong>{{ displayMoney(plan.summary.budget) }}</strong>
          </div>
          <div class="info-item">
            <span>总花费</span>
            <strong>{{ displayMoney(plan.summary.total_cost) }}</strong>
          </div>
          <div class="info-item">
            <span>人数</span>
            <strong>{{ plan.summary.people_count }}</strong>
          </div>
          <div class="info-item">
            <span>酒店档次</span>
            <strong>{{ plan.summary.hotel_level }}</strong>
          </div>
        </div>

        <div class="weather-box">
          <strong>天气：</strong>{{ plan.summary.weather_summary }}
        </div>
      </section>

      <section class="card" v-if="plan">
        <h3>推荐景点</h3>
        <div class="poi-list">
          <div class="poi-card" v-for="poi in plan.poi_details" :key="poi.name + (poi.location || '')">
            <div class="poi-title">{{ poi.name }}</div>
            <div class="poi-meta">{{ poi.address || "暂无地址" }}</div>
            <div class="poi-meta">坐标：{{ poi.location || "暂无" }}</div>
            <div class="poi-meta" v-if="poi.type">类型：{{ poi.type }}</div>
          </div>
        </div>
      </section>

      <section class="card two-col" v-if="plan">
        <div>
          <h3>推荐美食</h3>
          <ul>
            <li v-for="food in plan.recommended_foods" :key="food">{{ food }}</li>
          </ul>
        </div>
        <div>
          <h3>酒店建议</h3>
          <p>{{ plan.hotel_recommendation }}</p>
        </div>
      </section>

      <section class="card" v-if="plan">
        <h3>每日行程</h3>
        <div class="timeline">
          <div class="timeline-item" v-for="item in plan.daily_plan" :key="item.day">
            <div class="timeline-day">Day {{ item.day }}</div>
            <div class="timeline-content">
              <p><strong>上午：</strong>{{ item.morning }}</p>
              <p><strong>下午：</strong>{{ item.afternoon }}</p>
              <p><strong>晚上：</strong>{{ item.evening }}</p>
              <p><strong>预计花费：</strong>{{ displayMoney(item.estimated_cost) }}</p>
            </div>
          </div>
        </div>
      </section>

      <section class="card two-col" v-if="plan">
        <div>
          <h3>预算拆分</h3>
          <ul class="budget-list">
            <li>
              <span>酒店</span>
              <strong>{{ displayMoney(plan.budget_breakdown.hotel_cost) }}</strong>
            </li>
            <li>
              <span>餐饮</span>
              <strong>{{ displayMoney(plan.budget_breakdown.food_cost) }}</strong>
            </li>
            <li>
              <span>交通</span>
              <strong>{{ displayMoney(plan.budget_breakdown.transport_cost) }}</strong>
            </li>
            <li>
              <span>景点</span>
              <strong>{{ displayMoney(plan.budget_breakdown.attraction_cost) }}</strong>
            </li>
            <li>
              <span>总计</span>
              <strong>{{ displayMoney(plan.budget_breakdown.total_cost) }}</strong>
            </li>
            <li>
              <span>预算内</span>
              <strong>{{ formatBudgetStatus(plan.budget_breakdown.within_budget) }}</strong>
            </li>
          </ul>
        </div>

        <div>
          <h3>地图与路线</h3>
          <MapView :map-data="plan.map_data" :route-info="plan.route_info"/>
        </div>
      </section>

      <section class="card" v-if="plan">
        <h3>建议</h3>
        <ul>
          <li v-for="tip in plan.tips" :key="tip">{{ tip }}</li>
        </ul>
      </section>

      <section class="card" v-if="plan">
        <h3>最终说明</h3>
        <pre class="final-answer">{{ plan.final_answer }}</pre>
      </section>

      <section class="card" v-if="plan && plan.debug_info">
        <h3>调试信息</h3>
        <pre class="debug-box">{{ JSON.stringify(plan.debug_info, null, 2) }}</pre>
      </section>

      <section class="empty-state" v-if="!plan">
        <div class="empty-icon">🧭</div>
        <h2>还没有旅行计划</h2>
        <p>在左侧聊天框里直接输入你的旅行需求，我会自动创建或修改计划。</p>
      </section>
    </main>
  </div>
</template>

<script setup>
import {nextTick, ref} from "vue";
import MapView from "./components/MapView.vue";

const API_BASE = "http://127.0.0.1:8000";

const inputMessage = ref("");
const loading = ref(false);
const error = ref("");
const plan = ref(null);
const lastMeta = ref(null);
const chatBodyRef = ref(null);

const messages = ref([
  {
    role: "assistant",
    content:
        "你好，我是你的旅行助手。你可以直接告诉我目的地、天数、预算、兴趣偏好等信息，例如：我想去杭州玩3天，预算2500，想看自然风景和人文景点。"
  }
]);

function displayMoney(value) {
  if (value === null || value === undefined || value === "") return "-";
  const num = Number(value);
  return Number.isNaN(num) ? String(value) : `¥${num.toFixed(2)}`;
}

function formatBudgetStatus(value) {
  if (value === true) return "是";
  if (value === false) return "否";
  return "未知";
}

function buildChatHistoryPayload() {
  return messages.value.map((msg) => ({
    role: msg.role,
    content: msg.content
  }));
}

function scrollChatToBottom() {
  nextTick(() => {
    const el = chatBodyRef.value;
    if (el) {
      el.scrollTop = el.scrollHeight;
    }
  });
}

async function sendMessage() {
  const message = inputMessage.value.trim();
  if (!message || loading.value) return;

  error.value = "";
  messages.value.push({
    role: "user",
    content: message
  });
  inputMessage.value = "";
  loading.value = true;
  scrollChatToBottom();

  try {
    const payload = {
      message,
      previous_plan: plan.value,
      chat_history: buildChatHistoryPayload()
    };

    const res = await fetch(`${API_BASE}/chat_plan`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });

    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.error || data.message || "请求失败");
    }

    plan.value = data.plan;
    lastMeta.value = data.meta;

    messages.value.push({
      role: "assistant",
      content: data.meta?.assistant_reply || "已生成结果。"
    });

    scrollChatToBottom();
  } catch (e) {
    error.value = e.message || "请求失败";
    messages.value.push({
      role: "assistant",
      content: `抱歉，这次处理失败了：${error.value}`
    });
    scrollChatToBottom();
  } finally {
    loading.value = false;
  }
}

function fillDemo1() {
  inputMessage.value = "我想去杭州玩3天，预算2500，想看自然风景和人文景点，住舒适型酒店";
}

function fillDemo2() {
  inputMessage.value = "我想去上海玩2天，预算2200，想去城市地标和美食打卡";
}

function fillDemo3() {
  inputMessage.value = "预算降到1800，改成2天，尽量保留自然景点，酒店便宜一点";
}

function resetAll() {
  inputMessage.value = "";
  loading.value = false;
  error.value = "";
  plan.value = null;
  lastMeta.value = null;
  messages.value = [
    {
      role: "assistant",
      content:
          "你好，我是你的旅行助手。你可以直接告诉我目的地、天数、预算、兴趣偏好等信息，例如：我想去杭州玩3天，预算2500，想看自然风景和人文景点。"
    }
  ];
  scrollChatToBottom();
}

async function copyPlan() {
  if (!plan.value) return;
  await navigator.clipboard.writeText(JSON.stringify(plan.value, null, 2));
  alert("已复制结果 JSON");
}
</script>