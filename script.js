document.addEventListener("DOMContentLoaded", () => {
  const search = document.getElementById("search");
  const filter = document.getElementById("riskFilter");
  const table = document.getElementById("studentTable");
  function applyFilters(){
    if(!table) return;
    const q=(search?.value||"").toLowerCase();
    const f=filter?.value||"All";
    table.querySelectorAll("tbody tr").forEach(row=>{
      const matchText=(row.dataset.search||"").toLowerCase().includes(q);
      const matchRisk=f==="All" || row.dataset.risk===f;
      row.style.display=(matchText && matchRisk)?"":"none";
    });
  }
  search?.addEventListener("input",applyFilters);
  filter?.addEventListener("change",applyFilters);
});