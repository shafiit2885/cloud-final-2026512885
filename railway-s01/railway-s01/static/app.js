const API = "/api";
const COLORS = {"TOO HUMID":"#1d5fa8","OPTIMAL":"#24783c","DRY":"#a86400","STRESS":"#b3261e"};
const $ = id => document.getElementById(id);
let readings = [], chart;   // newest first

function render() {
  const r = readings[0];
  if (!r) return;
  $("vpd").textContent = r.vpd.toFixed(2) + " kPa";
  $("st").textContent = r.status;
  $("th").textContent = `${r.temperature} °C, ${r.humidity} % RH`;
  $("now").style.background = COLORS[r.status];
  const v = readings.slice(0, 20).map(x => x.vpd);
  $("range").textContent = `Min ${Math.min(...v).toFixed(2)} kPa, max ${Math.max(...v).toFixed(2)} kPa (${v.length} readings)`;
  $("rows").innerHTML = readings.slice(0, 20).map(x =>
    `<tr><td>${new Date(x.timestamp).toLocaleTimeString()}<td>${x.temperature}<td>${x.humidity}<td>${x.vpd}<td style="color:${COLORS[x.status]}">${x.status}</tr>`).join("");
}

$("go").onclick = async () => {
  if (!$("from").value || !$("to").value) return $("msg").textContent = "Pick both times.";
  const iso = id => new Date($(id).value).toISOString();
  const res = await fetch(`${API}/getHistory?start=${iso("from")}&to=${iso("to")}`);
  if (!res.ok) return $("msg").textContent = "History request failed: " + res.status;
  const data = (await res.json()).reverse();
  $("msg").textContent = data.length + " readings";
  chart?.destroy();
  chart = new Chart($("chart"), {type:"line", data:{
    labels: data.map(x => new Date(x.timestamp).toLocaleString()),
    datasets: [{label:"VPD (kPa)", data: data.map(x => x.vpd), borderColor:"#24783c"}]}});
};

(async () => {
  readings = await (await fetch(`${API}/getReadings`)).json();
  render();
  connect();
})().catch(e => $("st").textContent = "Cannot load data: " + e.message);

function connect() {
  const ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws");
  ws.onmessage = e => { readings = [JSON.parse(e.data), ...readings].slice(0, 50); render(); };
  ws.onclose = () => setTimeout(connect, 3000);
}
