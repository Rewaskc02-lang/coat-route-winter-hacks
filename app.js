const profile = document.querySelector("#profile");
const profileDetail = document.querySelector("#profile-detail");
const pickups = document.querySelector("#pickups");
const count = document.querySelector("#count");
const feedback = document.querySelector("#feedback");
let actor = "isha";
let busy = false;

function element(tag, content, className = "") {
  const node = document.createElement(tag);
  node.textContent = content;
  node.className = className;
  return node;
}

function show(message) {
  feedback.hidden = !message;
  feedback.textContent = message;
}

async function request(path, payload) {
  const headers = {"X-Demo-Profile": actor};
  const options = {headers};
  if (payload) {
    options.method = "POST";
    options.body = JSON.stringify(payload);
    headers["Content-Type"] = "application/json";
  }
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

function render(data) {
  if (!profile.options.length) {
    for (const [id, person] of Object.entries(data.profiles)) {
      profile.add(new Option(`${person.name} · ${person.zone}`, id));
    }
  }
  profile.value = actor;
  const person = data.profiles[actor];
  profileDetail.textContent = person.approved ? "Approved volunteer" : "Volunteer approval pending";
  const available = data.pickups.filter(item => item.status === "available").length;
  count.textContent = `${available} available`;
  pickups.replaceChildren(...data.pickups.map(card));
}

function card(item) {
  const article = element("article", "");
  const top = element("div", "", "card-top");
  const label = {available: "Available", claimed: item.mine ? "Your pickup" : "Claimed", collected: "Collected"};
  const status = element("span", label[item.status], "status");
  status.dataset.state = item.status;
  top.append(element("span", item.zone, "zone"), status);
  article.append(top, element("h3", item.name), element("p", `${item.items} · ${item.window}`, "facts"));
  if (item.desk) {
    const directions = element("div", "", "directions");
    directions.append(element("p", item.desk), element("p", item.note));
    article.append(directions);
  }
  const actions = element("div", "", "actions");
  if (item.mine) {
    actions.append(button(item, "collect", "Mark collected"), button(item, "release", "Release"));
  } else if (item.status === "available") {
    actions.append(button(item, "claim", "Claim pickup"));
  }
  article.append(actions);
  return article;
}

function button(item, action, label) {
  const control = element("button", label);
  control.type = "button";
  control.dataset.action = action;
  control.addEventListener("click", () => run(async () => {
    render(await request("/api/action", {pickup: item.id, action}));
    const updates = {claim: "Pickup claimed. You can now see its collection point.",
      collect: "Pickup marked collected.", release: "Pickup released to the board."};
    show(updates[action]);
  }));
  return control;
}

async function run(operation) {
  if (busy) return;
  busy = true;
  profile.disabled = true;
  pickups.setAttribute("aria-busy", "true");
  try {
    await operation();
  } catch (error) {
    show(error.message);
  } finally {
    busy = false;
    profile.disabled = false;
    pickups.setAttribute("aria-busy", "false");
  }
}

profile.addEventListener("change", () => {
  actor = profile.value;
  pickups.replaceChildren();
  show("");
  run(async () => render(await request("/api/board")));
});
run(async () => render(await request("/api/board")));
