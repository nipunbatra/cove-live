const shots = [
  ["selection","Group selection","Three selected files in Projects with a group inspector, Today and the Dock"],
  ["commands","Command palette","Files commands and keyboard shortcuts in a searchable Tantu UI palette"],
  ["picker","Copy to folder","Copy sheet with three selected files and shortcuts to favorite folders"],
  ["windows","Copy between windows","Two tiled Files windows with Python search results in Projects copied to Downloads"],
  ["tiles","Larger controls","Files and Settings side by side at 120 percent with increased contrast and the screen reader switch"],
  ["native","Files inspector","Cove Files with three tabs, a saved search and the inspector for readings.csv"],
  ["overview","Workspace Overview","Six window previews below four desks with drop targets"],
  ["files","Files","Three tabs keep Projects, Downloads and Documents open in one window"],
  ["search","Global Search","Searching for solar inside the project CSV and Python source"],
  ["gallery","Cove UI Gallery","A dark component preview with a violet accent and a sample note"],
  ["desktop","Estuary","The Dock and menu bar over the blue waves of the Estuary wallpaper"],
  ["controls","Control Center","Control Center with volume, dark appearance and app shortcuts"],
  ["monitor","Activity Monitor","Live CPU and memory graphs with processes sorted by CPU use"],
  ["launcher","Applications","Searchable grid of installed Linux applications"],
  ["workflow","Text Editor & Terminal","Python source alongside the output in Bash"],
  ["preview","Preview","A photograph opened in Cove Preview"],
  ["settings","Settings","Dark appearance, violet accent, stronger contrast and 110% interface size"],
  ["preferences","Files preferences","Reopen tabs, index filenames, choose a starting folder and set the default view"],
  ["calendar","Calendar & Calculator","A January agenda beside a calculation in two Blood windows"],
  ["notifications","Notifications","Notification Center and a desktop banner"]
];
const byId = id => document.getElementById(id);
const modal = byId("lightbox");
let index = 0;
function select(i) {
  index = (i + shots.length) % shots.length;
  const [id, title, alt] = shots[index];
  for (const el of [byId("current"), byId("large")]) {
    el.src = "images/gallery/" + id + ".webp";
    el.alt = alt;
  }
  byId("original").href = "images/" + id + ".png";
  byId("position").textContent = String(index + 1).padStart(2,"0") + " / " + String(shots.length).padStart(2,"0");
  byId("caption").textContent = byId("description").textContent = title;
  [...byId("thumbs").children].forEach((button,k) => button.setAttribute("aria-pressed", String(k === index)));
}
shots.forEach(([id,title],i) => {
  const b = document.createElement("button");
  const image = new Image();
  image.width = 240;
  image.height = 150;
  image.src = "images/gallery/" + id + "-thumb.webp";
  image.alt = "";
  b.append(image);
  b.title = title;
  b.setAttribute("aria-label","Show " + title);
  b.onclick = () => select(i);
  byId("thumbs").append(b);
});
for(const id of ["prev","back"])byId(id).onclick = () => select(index - 1);
for(const id of ["next","forward"])byId(id).onclick = () => select(index + 1);
byId("expand").onclick = () => modal.showModal();
byId("close").onclick = () => modal.close();
modal.onclick = e => { if(e.target === modal)modal.close(); };
document.querySelectorAll("[data-slide]").forEach(button => {
  button.onclick = () => {
    select(shots.findIndex(([key]) => key === button.dataset.slide));
    modal.showModal();
  };
});
document.addEventListener("keydown",e => {
  if(!modal.open && !byId("tour").contains(document.activeElement))return;
  if(e.key === "ArrowLeft" || e.key === "ArrowRight"){
    e.preventDefault();
    select(index + (e.key === "ArrowLeft" ? -1 : 1));
  }
});
let start;
byId("current").addEventListener("touchstart",e => { start = e.touches[0].clientX; },{passive:true});
byId("current").addEventListener("touchend",e => {
  const d = e.changedTouches[0].clientX - start;
  if(Math.abs(d)>50)select(index + (d<0?1:-1));
});
select(0);
