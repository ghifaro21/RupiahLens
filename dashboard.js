// Antarmuka Streamlit. Harga, peluang kelas, dan metrik berasal dari engine.py.
export default function ({parentElement, data}) {
  const root = parentElement.querySelector("#rupiahlens")
  if (!root || !data) return
  const {dates, prices, start, forecasts, actualRisk, scores, thresholds} = data
  const last = dates.length - 1
  const calendar = dates.concat(data.upcoming)
  const names = {RF: "Random Forest", XGB: "XGBoost"}
  const risks = ["Rendah", "Sedang", "Tinggi"]
  const ranges = {"7H": "7 hari", "1B": "1 bulan", "3B": "3 bulan", "6B": "6 bulan", "1T": "1 tahun", "Semua": "Seluruh riwayat"}
  const $ = selector => root.querySelector(selector)
  const format = (value, n=0) => value.toLocaleString("id-ID", {minimumFractionDigits:n, maximumFractionDigits:n})
  const rp = (value, n=0) => "Rp" + format(value,n)
  const dateText = (i, short=false) => new Date(calendar[i]+"T12:00:00").toLocaleDateString("id-ID", {
    day:"numeric", month:short?"short":"long", year:"numeric"
  })
  const interval = i => calendar[i+1].slice(0,7)===calendar[i+5].slice(0,7)
    ? Number(calendar[i+1].slice(-2))+"–"+dateText(i+5)
    : dateText(i+1,true)+" – "+dateText(i+5,true)
  const signed = (v,n=0) => (v>0 ? "+" : v<0 ? "−" : "") + format(Math.abs(v),n)
  const outlook = v => v>0 ? "Melemah" : v<0 ? "Menguat" : "Stabil"
  const initialModel = data.winners.Regresi.split(" ")[0]
  let page = "overview", model = initialModel, period = "6B", sim = last
  let expanded = false, offset = 0, priorFocus, plotObserver, theme = "light"
  try { theme = localStorage.getItem("rupiahlens-theme")==="dark"?"dark":"light" } catch {}
  root.dataset.theme = theme

  const paths = {
    grid:'<rect x="3" y="3" width="7" height="7" rx="1.6"/><rect x="14" y="3" width="7" height="7" rx="1.6"/><rect x="3" y="14" width="7" height="7" rx="1.6"/><rect x="14" y="14" width="7" height="7" rx="1.6"/>',
    clock:'<path d="M3 11a9 9 0 1 1 2.4 7M3 5v6h6M12 7v5l3 2"/>',
    bars:'<path d="M4 20h16M6 16v-5m6 5V4m6 12V8" stroke-width="2.2"/>',
    help:'<circle cx="12" cy="12" r="9.5"/><path d="M9 9a3.1 3.1 0 1 1 5 2.5c-1.5.9-2 1.2-2 2.5m0 3h.01"/>',
    moon:'<path d="M20.6 14a9 9 0 1 1-10.7-10.7A8 8 0 0 0 20.6 14Z"/>',
    sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19M5 19l1.4-1.4M17.6 6.4 19 5"/>',
    calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7.5 3v4M16.5 3v4M3 10h18M8 14h1m3 0h1m3 0h1M8 17h1m3 0h1"/>',
    download:'<path d="M12 3v12m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>',
    info:'<circle cx="12" cy="12" r="9.2"/><path d="M12 11v5m0-9v.4"/>',
    up:'<path d="M5 19 19 5M6 5h13v13"/>',
    down:'<path d="M5 5l14 14M6 19h13V6"/>',
    right:'<path d="M4 12h16m-7-7 7 7-7 7"/>',
    next:'<path d="m9 6 6 6-6 6"/>', prev:'<path d="m15 6-6 6 6 6"/>',
    chevron:'<path d="m6 9 6 6 6-6"/>',
    close:'<path d="m6 6 12 12M18 6 6 18"/>',
    forecast:'<path d="M2 18l7-7 4 4L22 6m-7 0h7v7"/>',
    wave:'<path d="M2 12h4l4-9 4 18 3-9h5"/>',
    check:'<path d="m4 12 5 5 11-11"/>',
    reverse:'<path d="M3 7h17l-4-4m5 14H4l4 4"/>',
    more:'<path d="M4 7h16M4 12h16M4 17h16"/>',
  }
  const icon = (name,size=18) => `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${paths[name]}</svg>`
  const brand = `<svg class="mark" aria-hidden="true" width="38" height="38" viewBox="0 0 40 40" fill="none">
      <circle cx="17.5" cy="17.5" r="14" stroke="currentColor" stroke-width="4.5"/>
      <path stroke="currentColor" stroke-width="4.6" stroke-linecap="round" d="m28 28 8 8"/>
      <path d="m6 22 8-8 5.5 5.5 9-9" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>
    </svg><span>Rupiah<b>lens</b></span>`
  const flags = `<div class="flags" aria-hidden="true"><svg viewBox="0 0 40 40"><rect width="40" height="40" fill="#fff"/>
    ${Array.from({length:7},(_,i)=>`<rect y="${i*80/13}" width="40" height="3.09" fill="#ce384a"/>`).join("")}
    <rect width="21" height="21.54" fill="#2a437b"/>
    ${Array.from({length:5},(_,r)=>Array.from({length:5},(_,i)=>`<circle cx="${i*4+2+(r%2)}" cy="${r*4.2+2.4}" r=".91" fill="white"/>`).join("")).join("")}
    </svg><svg viewBox="0 0 40 40"><rect width="40" height="40" fill="white"/><rect width="40" height="20" fill="#ec313b"/></svg></div>`

  // Garis ukiran bergaya ornamen uang kertas.
  const engraving = `<svg class="engraving" viewBox="0 0 410 210" preserveAspectRatio="none" aria-hidden="true">
    <g stroke="#7cf0c8" stroke-width=".75" fill="none">
    ${Array.from({length:46},(_,i)=>`<path d="M ${40+i*3} 232 C ${265+i*3} ${147-i*2.7}, ${290-i*2.6} ${315-i*3.3}, 435 ${50+i*2.85}"/>`).join("")}
    </g><g stroke="#99fad8" fill="none" stroke-width=".65" opacity=".6">
    ${Array.from({length:34},(_,i)=>`<path d="M ${120+i*4} 230 Q ${295+i*3} ${205-i*3.2} 430 ${125-i*3.1}"/>`).join("")}
    </g></svg>`
  const info = (topic,label) => `<button class="info" data-help="${topic}" title="${label}" aria-label="${label}">${icon("info",16)}</button>`
  const navItems = [["overview","grid","Ringkasan"],["future","clock","Simulasi"],["performance","bars","Performa model"]]
  function header(){
    return `<header><div class="wrap top">
      <button class="brand" data-page="overview" aria-label="Beranda Rupiahlens">${brand}</button>
      <nav aria-label="Menu utama">${navItems.map(([id,glyph,title])=>`<button data-page="${id}" ${(page===id || (page==="simulation" && id==="future"))?'aria-current="page"':""}>${icon(glyph,17)}${title}</button>`).join("")}</nav>
      <div class="tools"><button class="guide" data-help="guide" aria-label="Panduan">${icon("help",18)}<span>Panduan</span></button>
      <button class="theme" data-theme-switch aria-label="Ganti tema" title="Ganti tema">${icon(theme==="light"?"moon":"sun",20)}</button></div>
    </div></header>`
  }
  const deltaMark = x => icon(x>0?"up":x<0?"down":"right",16)
  const movement = x => x>0?"positive":x<0?"negative":"neutral"
  function chartCard(i){
    const delta = prices[i] - prices[i-1]
    return `<section class="card chartcard">
      <div class="chart-top"><div>
      <h2 class="price-title">Kurs JISDOR ${info("kurs","Tentang kurs JISDOR")}</h2>
      <div class="quote"><strong>${rp(prices[i])}</strong>
        <span class="change ${movement(delta)}">${deltaMark(delta)} ${signed(delta)} (${signed(delta/prices[i-1]*100,2)}%)</span></div>
      </div><div class="ranges" role="group" aria-label="Rentang grafik">${Object.entries(ranges).map(([key,label])=>
        `<button data-period="${key}" aria-pressed="${period===key}" title="${label}">${key}</button>`).join("")}
      </div></div>
      <div class="plot" tabindex="0" aria-label="Grafik kurs JISDOR. Gunakan panah kiri dan kanan untuk melihat setiap kurs."></div>
      <div class="summary"></div>
    </section>`
  }
  const modelSelect=()=>`<label class="select">${names[model]}${icon("chevron",15)}
          <select aria-label="Pilih model prediksi" id="model">${Object.entries(names).map(([key,name])=>
            `<option value="${key}" ${model===key?"selected":""}>${name}</option>`).join("")}</select>
        </label>`
  function forecastCard(i){
    const [estimated,...probs] = forecasts[model][i-start]
    const delta = estimated-prices[i], risk = probs.indexOf(Math.max(...probs))
    return `<section class="card forecast">
      <div class="green">${engraving}
        <div class="row"><h2>${icon("forecast",21)} Prediksi kurs</h2>
        ${modelSelect()}</div>
        <div class="horizon">${i===last?"Perkiraan untuk ":"Kurs untuk "}${dateText(i+1)} ${i===last?info("jadwal","Tentang tanggal prediksi"):""}</div>
        <strong>${rp(estimated,2)}</strong>
        <div class="projection">${deltaMark(delta)} ${delta>0?"+":delta<0?"−":""}${rp(Math.abs(delta),2)} <i></i> Rupiah ${outlook(delta).toLowerCase()}</div>
      </div>
      <div class="risk">
        <div class="row"><h2>Volatilitas ${info("vol","Cara membaca volatilitas")}</h2>
        <span class="tag level-${risk}"><i></i>${risks[risk]}</span></div>
        <p>5 publikasi · ${interval(i)}${i+5>last?"*":""}</p>
        <div class="bars">${probs.map((prob,k)=>`<div class="bar level-${k}"><span>${risks[k]}</span><div class="track"><div style="width:${prob*100}%"></div></div><b>${format(prob*100,1)}%</b></div>`).join("")}</div>
      </div></section>`
  }
  function overviewHeading(){
    return `<div class="intro"><div class="pair">${flags}
      <div><h1>USD/IDR</h1><p>Dolar AS ke Rupiah Indonesia</p></div></div>
      <div class="actions"><div class="updated">${icon("calendar",17)}Data per ${dateText(last)}</div>
      <button class="outline download" data-download="history">${icon("download",17)}Unduh data</button></div>
    </div>`
  }
  function historyTable(){
    const size = expanded?10:5
    const from = last-offset, to = Math.max(0,from-size+1)
    let rows = ""
    for(let i=from;i>=to;i--){
      const d=prices[i]-prices[i-1]
      rows+=`<tr><td>${dateText(i)}</td><td><b>${rp(prices[i])}</b></td>
        <td class="${movement(d)}">${i?signed(d):"—"}</td>
        <td class="${movement(d)}">${i?deltaMark(d)+signed(d/prices[i-1]*100,2)+"%":"—"}</td>
        <td class="direction"><span class="tag ${i?movement(-d):"neutral"}">${i?outlook(d):"—"}</span></td></tr>`
    }
    return `<section class="card history"><div class="row table-title"><h2>Riwayat kurs</h2>
      <button class="link" data-history>${expanded?"Tampilkan ringkas":"Lihat semua"} ${icon(expanded?"prev":"right",16)}</button></div>
      <div class="scroll"><table><thead><tr><th>Tanggal</th><th>Kurs JISDOR</th><th>Perubahan (Rp)</th><th>Perubahan (%)</th><th class="direction">Posisi rupiah</th></tr></thead><tbody>${rows}</tbody></table></div>
      ${expanded?`<div class="pager"><span>${format(offset+1)}–${format(last-to+1)} dari ${format(prices.length)} publikasi</span>
       <button class="outline" aria-label="Halaman sebelumnya" data-offset="-10" ${offset===0?"disabled":""}>${icon("prev")}</button>
       <button class="outline" aria-label="Halaman berikutnya" data-offset="10" ${to===0?"disabled":""}>${icon("next")}</button></div>`:""}
    </section>`
  }

  function drawChart(end){
    const future=page==="future"
    const series=future?prices.concat(projections[model]):prices
    if(future) end=last+stepsTo(target)
    const plot = $(".plot")
    if(!plot) return
    const w=plot.clientWidth,h=plot.clientHeight
    if(w<20 || h<20) return
    const since = new Date(calendar[end]+"T12:00:00")
    if(period==="7H") since.setDate(since.getDate()-6)
    else if(period!=="Semua"){
      const day=since.getDate()
      since.setDate(1)
      since.setMonth(since.getMonth()-(period==="1T"?12:parseInt(period)))
      since.setDate(Math.min(day, new Date(since.getFullYear(),since.getMonth()+1,0).getDate()))
    }
    let begin=end
    if(period==="Semua") begin=0
    else while(begin>0 && new Date(calendar[begin-1]+"T12:00:00")>=since) begin--
    begin=Math.min(begin,end-1)
    if(future) begin=last-Math.max(22,Math.round((end-last)*0.32))
    const values=series.slice(begin,end+1)
    const low=Math.min(...values), high=Math.max(...values), avg=values.reduce((a,b)=>a+b,0)/values.length
    const span=Math.max(high-low,5), magnitude=10**Math.floor(Math.log10(span/4))
    const step=[1,1.25,1.5,2,2.5,3,4,5,6,7.5,8,10].map(x=>x*magnitude).find(x=>x>=span/4)
    const bottom=Math.floor(low/step)*step, top=Math.ceil(high/step)*step
    const x0=w<420?45:56, x1=w-15,y0=15,y1=h-34
    const x=i=>x0+(i-begin)/(end-begin)*(x1-x0)
    const y=p=>y0+(top-p)/(top-bottom)*(y1-y0)
    let grid=""
    for(let v=bottom;v<=top+1e-8;v+=step){
      grid+=`<line x1="${x0}" x2="${w-5}" y1="${y(v)}" y2="${y(v)}" stroke="var(--grid)" stroke-dasharray="4 4"/><text x="0" y="${y(v)+4}">${format(v,Number.isInteger(v)?0:1)}</text>`
    }
    const ticks = Math.min(values.length, Math.max(3,Math.min(7,Math.floor((x1-x0)/88)+1)))
    for(let t=0;t<ticks;t++){
      const i=begin+Math.round(t/(ticks-1)*(end-begin))
      const label=new Date(calendar[i]+"T12:00:00").toLocaleDateString("id-ID",
        !future && period==="Semua"?{year:"numeric"}:(future?end-begin>135:period==="1T")?{year:"2-digit",month:"short"}:{month:"short",day:"numeric"})
      grid+=`<text x="${t===ticks-1?w-2:x(i)}" y="${h-7}" text-anchor="${t===0?"start":t===ticks-1?"end":"middle"}">${label}</text>`
    }
    const cutoff=future?last:end
    const futureLine=series.slice(cutoff,end+1).map((p,t)=>`${t?"L":"M"}${x(cutoff+t).toFixed(2)},${y(p).toFixed(2)}`).join(" ")
    const line=series.slice(begin,cutoff+1).map((p,t)=>`${t?"L":"M"}${x(begin+t).toFixed(2)},${y(p).toFixed(2)}`).join(" ")
    plot.innerHTML=`<svg width="100%" height="100%" aria-hidden="true"><defs>
      <linearGradient id="wash" x1="0" x2="0" y1="0" y2="1">
        <stop offset="0" stop-color="var(--line)" stop-opacity=".22"/>
        <stop offset="1" stop-color="var(--line)" stop-opacity=".012"/>
      </linearGradient></defs>${grid}
      <path d="${line}V${y1}H${x0}Z" fill="url(#wash)"/>
      <path d="${line}" stroke="var(--line)" stroke-width="${values.length>600?1.6:2.65}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
      ${end>last?`<line x1="${x(last)}" x2="${x(last)}" y1="${y0}" y2="${y1}" stroke="var(--light)" stroke-dasharray="4 4"/>
      <path d="${futureLine}" fill="none" stroke="#e89a34" stroke-width="2.75" stroke-linecap="round" stroke-dasharray="6 5"/>
      <circle cx="${x(last)}" cy="${y(series[last])}" fill="var(--line)" stroke="var(--panel)" stroke-width="2" r="5"/>`:""}
      <g style="color:${end>last?"#e89a34":"var(--line)"}" transform="translate(${x1},${y(series[end])})">
        <circle r="10" fill="currentColor" opacity=".15"/><circle r="5.2" fill="currentColor" stroke="var(--panel)" stroke-width="2"/>
      </g>
      <g class="cursor" visibility="hidden"><line y1="${y0}" y2="${y1}" stroke="var(--accent)" stroke-dasharray="3 3"/><circle r="5" fill="var(--line)" stroke="var(--panel)" stroke-width="2"/></g>
      </svg><div class="tooltip" aria-live="polite" hidden></div>`
    if(!future) $(".summary").innerHTML=[["Terendah",low,"down"],["Rata-rata",avg,""],["Tertinggi",high,"up"]].map(([title,num,arrow])=>
      `<div><span>${arrow?icon(arrow,15):""}${title}</span><b>${rp(num)}</b></div>`).join("")
    const cursor=$(".cursor"), tip=$(".tooltip")
    let at=end
    function showPoint(index){
      at=Math.max(begin,Math.min(end,index))
      const px=x(at),py=y(series[at])
      cursor.setAttribute("visibility","visible")
      cursor.setAttribute("transform",`translate(${px} 0)`)
      cursor.querySelector("circle").setAttribute("cy",py)
      tip.hidden=false
      tip.innerHTML=`${at>last?"Proyeksi · ":""}${dateText(at,true)}<strong>${rp(series[at],at>last?2:0)}</strong>`
      tip.style.left=Math.max(0,px> w-tip.offsetWidth-20 ? px-tip.offsetWidth-14:px+14)+"px"
      tip.style.top=Math.max(0,Math.min(py-31,h-tip.offsetHeight))+"px"
    }
    plot.onpointerdown=plot.onpointermove=event=>showPoint(begin+Math.round((event.clientX-plot.getBoundingClientRect().left-x0)/(x1-x0)*(end-begin)))
    plot.onpointerleave=plot.onblur=()=>{tip.hidden=true;cursor.setAttribute("visibility","hidden")}
    plot.onkeydown=event=>{
      if(["ArrowLeft","ArrowRight"].includes(event.key)){
        event.preventDefault()
        showPoint(at+(event.key==="ArrowLeft"?-1:1))
      }
      if(event.key==="Escape") plot.onblur()
    }
  }


  // Pemilih tanggal tujuan. Hari tanpa publikasi memakai acuan sebelumnya.
  const {upcoming,projections}=data
  const dayISO=(iso,n)=>{
    const d=new Date(iso+"T00:00:00Z")
    d.setUTCDate(d.getUTCDate()+n)
    return d.toISOString().slice(0,10)
  }
  const targetText=iso=>new Date(iso+"T12:00:00").toLocaleDateString("id-ID",{day:"numeric",month:"long",year:"numeric"})
  const firstDay=dayISO(dates[last],1), finalDay=upcoming.at(-1)
  let target=upcoming[0], projOffset=0
  const stepsTo=iso=>upcoming.filter(date=>date<=iso).length
  function predictionFor(iso){
    const n=stepsTo(iso), on=calendar[last+n]
    return {n,on,closed:on!==iso,RF:n?projections.RF[n-1]:prices[last],XGB:n?projections.XGB[n-1]:prices[last]}
  }
  function futureHeading(){
    const {closed,on,n}=predictionFor(target)
    const subtitle=closed?`JISDOR tidak terbit pada ${targetText(target)}. Menampilkan ${n?"proyeksi":"kurs"} ${targetText(on)}.`:
      `Data terakhir ${dateText(last)} · Pilih tanggal tujuan untuk melihat perkiraan kurs.`
    return `<div class="intro simulation"><div><h1>Prediksi berdasarkan tanggal</h1>
      <p>${subtitle}</p></div>
      <div class="date-tools">
        <button class="link" data-jump>Uji historis ${icon("clock",16)}</button>
        <div class="steps">
          <button class="outline" data-day="-1" aria-label="Hari sebelumnya" ${target===firstDay?"disabled":""}>${icon("prev")}</button>
          <label class="outline pick-date" title="Pilih tanggal tujuan">${icon("calendar",17)}<b>${targetText(target)}</b>${icon("chevron",15)}
            <input type="date" id="target" aria-label="Tanggal tujuan" lang="id" min="${firstDay}" max="${finalDay}" value="${target}" required>
          </label>
          <button class="outline" data-day="1" aria-label="Hari berikutnya" ${target===finalDay?"disabled":""}>${icon("next")}</button>
        </div>
      </div></div>`
  }
  function futurePanels(){
    const base=prices[last], result=predictionFor(target), {n,on,closed}=result
    const amount=result[model], change=amount-base
    const caption=closed?(n?"Proyeksi terakhir":"Kurs terakhir"):n===1?"Prediksi kurs":"Proyeksi kurs"
    const summary=closed?`${targetText(target)} jatuh pada ${[6,0].includes(new Date(target+"T12:00:00").getDay())?"akhir pekan":"hari libur Bank Indonesia"}. JISDOR tidak terbit. Nilai yang ditampilkan berasal dari ${n?"proyeksi":"publikasi"} ${targetText(on)}.`:
      n===1?"Model menggunakan kurs aktual terakhir untuk memperkirakan satu publikasi berikutnya.":
      `Proyeksi ${n} langkah memakai hasil prediksi sebelumnya sebagai masukan. Kesalahan dapat terakumulasi. Metrik uji satu langkah tidak mengukur akurasi untuk tanggal ini.`
    const shortcuts=[[upcoming[0],"Berikutnya"],[dayISO(dates[last],7),"+7 hari"],[dayISO(dates[last],30),"+30 hari"],[dayISO(dates[last],90),"+90 hari"]]
    return `<div class="panels">
      <section class="card chartcard futurechart">
        <div class="chart-top"><h2>Pergerakan USD/IDR</h2>
        <div class="ranges">${shortcuts.map(([iso,label])=>`<button data-target="${iso}" aria-pressed="${target===iso}">${label}</button>`).join("")}</div></div>
        <div class="legend"><span>Kurs aktual</span><span>${names[model]} · proyeksi</span></div>
        <div class="plot" tabindex="0" aria-label="Grafik kurs aktual dan proyeksi, gunakan tombol panah untuk melihat nilai."></div>
        <div class="summary"><div><span>Kurs terakhir</span><b>${rp(base)}</b></div>
          <div><span>Jumlah langkah</span><b>${n} publikasi</b></div>
          <div><span>Perubahan</span><b>${signed(change/base*100,2)}%</b></div>
        </div>
      </section>
      <section class="card forecast">
        <div class="green">${engraving}
          <div class="row"><h2>${icon("forecast",20)} ${caption}</h2>${modelSelect()}</div>
          <div class="horizon">${targetText(on)}</div>
          <strong>${rp(amount,n?2:0)}</strong>
          <div class="projection">${n?`${deltaMark(change)} ${change>0?"+":change<0?"−":""}${rp(Math.abs(change),2)} <i></i> Rupiah ${outlook(change).toLowerCase()}`:"Tidak ada publikasi baru"}</div>
        </div>
        <div class="risk comparison-models">
          <div class="row"><h2>Perbandingan model</h2>${info("proyeksi","Penjelasan proyeksi")}</div>
          <p>${n?"Estimasi untuk "+targetText(on):"Tanpa prediksi untuk tanggal libur"}</p>
          ${Object.entries(names).map(([key,label])=>`<div class="row modelrow ${model===key?"chosen":""}">${label}<b>${n?rp(result[key],2):"—"}</b></div>`).join("")}
          <div class="row modelrow">Random Walk<b>${n?rp(base,2):"—"}</b></div>
        </div>
      </section>
    </div><div class="callout">${icon("info",18)}<div><b>${closed?"Tidak ada publikasi pada "+targetText(target):n===1?"Prediksi satu langkah":"Proyeksi bertahap hingga "+targetText(target)}</b><p>${summary}</p></div></div>`
  }
  function futureTable(){
    const {n}=predictionFor(target)
    if(!n) return `<section class="card table-title row"><h2>Publikasi berikutnya</h2><button class="link" data-target="${upcoming[0]}">${targetText(upcoming[0])} ${icon("right",16)}</button></section>`
    const count=Math.min(8,n-projOffset)
    let rows=""
    for(let i=n-projOffset-1;i>=n-projOffset-count;i--){
      const diff=projections[model][i]-prices[last]
      rows+=`<tr><td>${targetText(upcoming[i])}</td><td>${i+1}</td><td>${rp(projections.RF[i],2)}</td><td>${rp(projections.XGB[i],2)}</td>
        <td class="${movement(diff)}">${signed(diff,2)}</td></tr>`
    }
    return `<section class="card history">
      <div class="row table-title"><h2>Jadwal proyeksi</h2><button class="link" data-download="projections">${icon("download",16)}Unduh CSV</button></div>
      <div class="scroll"><table><thead><tr><th>Tanggal</th><th>Langkah</th><th>Random Forest</th><th>XGBoost</th><th>Perubahan ${model} dari kurs terakhir (Rp)</th></tr></thead><tbody>${rows}</tbody></table></div>
      ${n>8?`<div class="pager"><span>${projOffset+1}–${projOffset+count} dari ${n} publikasi</span>
        <button class="outline" data-proj="-8" aria-label="Proyeksi lebih baru" ${!projOffset?"disabled":""}>${icon("prev")}</button>
        <button class="outline" data-proj="8" aria-label="Proyeksi lebih awal" ${projOffset+count===n?"disabled":""}>${icon("next")}</button></div>`:""}
    </section>`
  }
  function changeTarget(iso){
    if(!iso || iso<firstDay || iso>finalDay) return
    target=iso
    projOffset=0
    render()
  }

  function simulationHeading(){
    // Tanggal acuan tetap bisa dipilih sebelum realisasi tersedia.
    let choices=""
    for(let i=last;i>=start;i--) choices+=`<option value="${i}" ${i===sim?"selected":""}>${dateText(i)}</option>`
    return `<div class="intro simulation"><div><h1>Uji historis</h1>
      <p>Pilih tanggal acuan untuk membandingkan prediksi dengan realisasi.</p></div>
      <div class="date-tools">
        <button class="link" data-jump>Prediksi tanggal ${icon("forecast",16)}</button>
        <div class="steps"><button class="outline" data-step="-1" aria-label="Publikasi sebelumnya" ${sim===start?"disabled":""}>${icon("prev")}</button>
        <label class="select outline">${icon("calendar")}${dateText(sim)} ${icon("chevron",16)}
        <select id="simulation" aria-label="Tanggal acuan">${choices}</select></label>
        <button class="outline" data-step="1" aria-label="Publikasi berikutnya" ${sim===last?"disabled":""}>${icon("next")}</button></div>
      </div></div>`
  }
  function comparison(){
    const [estimate,...prob] = forecasts[model][sim-start]
    const actual=prices[sim+1], risk=prob.indexOf(Math.max(...prob)), actualClass=actualRisk[sim-start]
    const available=last-sim
    const status = available===0
      ? "Data terakhir pada "+dateText(sim)+". Kurs untuk publikasi berikutnya dan volatilitas lima publikasi ke depan belum dapat dibandingkan dengan realisasi."
      : available<5
        ? "Kurs berikutnya sudah tersedia. Kelas volatilitas aktual baru dapat dihitung setelah lima publikasi lengkap."
        : "Prediksi hanya memakai data hingga "+dateText(sim)+". Kurs dibandingkan dengan satu publikasi berikutnya, sedangkan volatilitas dihitung dari lima publikasi sesudahnya."
    return `<section class="card history comparison">
      <div class="row table-title"><h2>Prediksi dan realisasi</h2><span>${names[model]}</span></div>
      <div class="scroll"><table><thead><tr><th>Indikator</th><th>Periode target</th><th>Prediksi</th><th>Aktual</th><th>Hasil</th></tr></thead>
      <tbody><tr><td>Kurs JISDOR</td><td>${dateText(sim+1)}${available?"":"*"}</td><td><b>${rp(estimate,2)}</b></td><td>${available?rp(actual):"Belum tersedia"}</td>
      <td>${available?"Selisih "+rp(Math.abs(estimate-actual),2):'<span class="tag neutral">Menunggu publikasi</span>'}</td></tr>
      <tr><td>Volatilitas</td><td>${interval(sim)}${available<5?"*":""}</td><td><b>${risks[risk]}</b></td><td>${available>=5?risks[actualClass]:"Belum tersedia"}</td>
      <td>${available<5?`<span class="tag neutral">${available} dari 5 publikasi</span>`:`<span class="tag ${risk===actualClass?"positive":"negative"}">${risk===actualClass?"Sesuai":"Berbeda"}</span>`}</td></tr></tbody></table></div>
      <p class="note">${status}</p>
    </section>`
  }

  function performance(){
    const rowLabel = s=>s.startsWith("RF")?"Random Forest":s.startsWith("XGB")?"XGBoost":s
    const metric = (v,reg)=>reg?rp(v,3):format(v,4)
    function table(reg){
      const task=reg?"Regresi":"Klasifikasi"
      const metricName=reg?"MAE":"Macro F1"
      const rows=scores.filter(r=>r.Tugas===task &&
        (data.selected[task].includes(r.Skenario) || ["Random Walk","Persistence","Majority"].includes(r.Skenario)))
      const chosen=rowLabel(data.winners[task])
      const best=rows.slice().sort((a,b)=>(reg?1:-1)*(a[metricName]-b[metricName]))[0]
      const baseline=rows.find(r=>r.Skenario===(reg?"Random Walk":"Persistence"))
      const delta=reg?baseline.MAE-best.MAE:best[metricName]-baseline[metricName]
      const result=best===baseline?`${baseline.Skenario} memperoleh hasil uji terbaik.`:
        `${rowLabel(best.Skenario)} mencatat ${metricName} uji ${metric(delta,reg)} lebih ${reg?"rendah":"tinggi"} dari ${baseline.Skenario}.`
      const labels=[metricName+" latih",metricName+" validasi",metricName+" uji"].concat(
        reg?["RMSE uji","MAPE uji","Akurasi arah"]:["Akurasi uji","Presisi makro","Recall makro"])
      function modelRow(r){
        const main=[r.Training,r["Rerata CV"],r[metricName]].map(value=>metric(value,reg))
        const extra=reg
          ? [rp(r.RMSE,2),format(r["MAPE (%)"],4)+"%",format(r["DA (%)"],2)+"%"]
          : [format(100*r.Accuracy,2)+"%",format(r["Macro Precision"],4),format(r["Macro Recall"],4)]
        const cells=main.concat(extra).map((v,k)=>`<td data-label="${labels[k]}">${v}</td>`)
        return `<tr class="${best===r?"best":""}"><td>${rowLabel(r.Skenario)}</td>${cells.join("")}</tr>`
      }
      return `<section class="card report">
        <div class="row table-title"><h2>${reg?"Prediksi kurs":"Klasifikasi volatilitas"} ${info(reg?"mae":"f1","Penjelasan metrik")}</h2>
          <span>${rows[0].N} data uji · Acuan ${dateText(start,true)} – ${dateText(start+rows[0].N-1,true)}</span></div>
        <p class="explain">${reg?"Satu publikasi ke depan. MAE yang lebih kecil berarti prediksi lebih dekat ke kurs aktual.":"Lima publikasi ke depan. Macro F1 memberi bobot yang sama pada ketiga kelas. Semakin tinggi nilainya, semakin baik."}</p>
        <div class="scroll"><table><thead><tr><th>Model</th>${labels.map(label=>`<th>${label}</th>`).join("")}</tr></thead>
        <tbody>${rows.map(modelRow).join("")}</tbody></table></div>
        <p class="note">Notebook memilih <b>${chosen}</b> berdasarkan validasi. ${result}
          ${reg?"Hasil ini hanya mengukur prediksi satu langkah.":"Gunakan kelas volatilitas sebagai informasi pendamping."}</p>
      </section>`
    }
    return `<div class="intro"><div><h1>Performa model</h1><p>${format(dates.indexOf(data.testEnd)+1)} publikasi JISDOR · ${dateText(0)} – ${dateText(dates.indexOf(data.testEnd))}</p></div>
        <button class="outline" data-download="metrics">${icon("download",17)}Unduh metrik</button></div>
        ${table(true)}${table(false)}`
  }

  function openHelp(topic){
    const notes={
      proyeksi:["Membaca proyeksi","Random Forest dan XGBoost memperkirakan perubahan kurs untuk satu publikasi. Untuk tanggal lebih jauh, setiap kurs proyeksi dipakai dalam perhitungan fitur langkah berikutnya. Random Walk mempertahankan kurs aktual terakhir di setiap langkah.","Garis putus-putus memperlihatkan proyeksi bertahap. Garis bisa terlihat halus atau cenderung searah karena model tidak menerima pergerakan pasar baru. Ketidakpastian semakin besar untuk tanggal yang jauh.","Tanggal publikasi mengacu pada kalender nasional Bank Indonesia. Untuk hari libur, aplikasi menampilkan nilai dari tanggal publikasi sebelumnya."],
      jadwal:["Tanggal prediksi","Tanggal acuan adalah publikasi terakhir yang diketahui model. Estimasi kurs berlaku untuk satu publikasi sesudahnya. Perkiraan tanggal mengikuti hari kerja dan kalender libur nasional Bank Indonesia. Buka Simulasi untuk memilih tanggal lebih jauh.","Prediksi volatilitas merangkum besarnya fluktuasi selama lima publikasi. Untuk memperoleh prediksi kurs berikutnya, perbarui riwayat setelah kurs aktual terbit."],
      kurs:["Kurs JISDOR","JISDOR adalah kurs referensi Bank Indonesia untuk dolar AS terhadap rupiah. Jika kurs USD/IDR naik, satu dolar membutuhkan lebih banyak rupiah. Artinya rupiah melemah.","Perubahan di samping kurs dihitung dari publikasi sebelumnya. Nilai terendah, rata-rata, dan tertinggi mengikuti rentang grafik. H berarti hari, B berarti bulan, dan T berarti tahun."],
      vol:["Volatilitas","Volatilitas mengukur besar kecilnya fluktuasi kurs selama lima publikasi berikutnya. Kelas rendah berarti pergerakan diperkirakan relatif kecil, baik ke atas maupun ke bawah.","Panjang setiap batang menunjukkan peluang kelas menurut model. Kelas dengan peluang terbesar menjadi prediksi. Angka ini tidak menunjukkan akurasi model.","Batas kelas berasal dari data latih. Simpangan baku perubahan persentase harian di bawah "+format(thresholds[0],4)+"% tergolong rendah, di atas "+format(thresholds[1],4)+"% tergolong tinggi, dan di antaranya tergolong sedang."],
      guide:["Panduan Rupiahlens","Ringkasan menampilkan kurs JISDOR dari berkas riwayat. Periksa tanggal data sebelum membaca prediksi. Pilih rentang grafik dan arahkan penunjuk ke garis untuk melihat kurs pada suatu tanggal.","Pilih Random Forest atau XGBoost di kartu prediksi. Model memperkirakan kurs untuk satu publikasi berikutnya serta tingkat volatilitas untuk lima publikasi ke depan. Tanggal publikasi bisa melewati akhir pekan dan hari libur.","Di Simulasi, pilih tanggal tujuan. Proyeksi lebih dari satu langkah menggunakan hasil prediksi sebelumnya. Pilih Uji historis untuk membandingkan prediksi dengan kurs aktual pada data uji. Performa model merangkum hasil pengujian terhadap metode pembanding.","Unduh data menyimpan seluruh riwayat JISDOR dalam format CSV. Aplikasi memakai berkas lokal dan tidak mengambil kurs secara langsung."],
      mae:["Galat prediksi kurs","MAE menghitung rata-rata besarnya selisih prediksi dan aktual dalam rupiah. RMSE memberi bobot lebih besar pada kesalahan besar. MAPE menyatakan galat absolut dalam persen terhadap nilai aktual.","Akurasi arah menghitung kecocokan arah naik, turun, atau tetap. Random Walk selalu memakai kurs terakhir sehingga arahnya hanya cocok saat kurs tetap.","Angka validasi adalah rata-rata validasi silang berdasarkan waktu. Baris hijau menandai MAE terendah pada data uji. Keunggulan kecil belum menjamin hasil yang sama di masa depan."],
      f1:["Metrik volatilitas","Akurasi menghitung proporsi prediksi benar. Recall makro merata-ratakan proporsi kasus aktual yang dikenali pada tiap kelas. Macro F1 merata-ratakan skor F1 kelas rendah, sedang, dan tinggi.","Majority selalu memilih kelas yang paling sering muncul saat pelatihan. Persistence menganggap kelas volatilitas lima publikasi terakhir akan berlanjut. Baris hijau menandai Macro F1 uji tertinggi."]
    }
    const [title,...body]=notes[topic]
    const dialog=$("dialog")
    priorFocus=root.getRootNode().activeElement
    dialog.innerHTML=`<div class="row"><h2 id="help-title">${title}</h2><button class="outline" data-close aria-label="Tutup">${icon("close")}</button></div>${body.map(p=>`<p>${p}</p>`).join("")}`
    dialog.showModal()
    dialog.onclose=()=>priorFocus?.focus()
    dialog.onclick=event=>{
      const r=dialog.getBoundingClientRect()
      if(event.clientX<r.left || event.clientX>r.right || event.clientY<r.top || event.clientY>r.bottom) dialog.close()
    }
  }
  function download(which){
    const history=which==="history"
    const columns=Object.keys(scores[0])
    const records=which==="projections"?[["Tanggal","Langkah","Proyeksi_RF","Proyeksi_XGB","Tanggal_acuan","Kurs_acuan"],
      ...upcoming.slice(0,stepsTo(target)).map((iso,k)=>[iso,k+1,projections.RF[k].toFixed(2),projections.XGB[k].toFixed(2),dates[last],prices[last]])]:history?[["Tanggal","Kurs"],...dates.map((d,i)=>[d,prices[i]])]:
      [columns,...scores.map(r=>columns.map(c=>r[c]))]
    const csv=records.map(row=>row.join(",")).join("\r\n")
    const a=document.createElement("a")
    a.href=URL.createObjectURL(new Blob(["\uFEFF",csv],{type:"text/csv;charset=utf-8"}))
    a.download=which==="projections"?"Rupiahlens_proyeksi_"+target+".csv":history?"Rupiahlens_JISDOR.csv":"Rupiahlens_performa_model.csv"
    root.append(a)
    a.click()
    a.remove()
    setTimeout(()=>URL.revokeObjectURL(a.href),5000)
  }
  function render(){
    plotObserver?.disconnect()
    const overview=page==="overview", i=overview?last:sim
    const future=page==="future"
    const content=future?`${futureHeading()}${futurePanels()}<div id="details">${futureTable()}</div>`:page==="performance"?performance():`
      ${overview?overviewHeading():simulationHeading()}
      <div class="panels">${chartCard(i)}${forecastCard(i)}</div>
      ${i+5>last?`<div class="calendar-note"><span>* Perkiraan tanggal publikasi mengikuti <a href="https://www.bi.go.id/id/publikasi/kalender/default.aspx" target="_blank" rel="noopener noreferrer">kalender Bank Indonesia</a>.</span><button class="link" data-page="future">Prediksi tanggal lain ${icon("right",16)}</button></div>`:""}
      <div id="details">${overview?historyTable():comparison()}</div>`
    root.innerHTML=`${header()}<main class="wrap">${content}
      <div class="foot">
        <span>Sumber data · Bank Indonesia (JISDOR)</span>
        <span>© 2026 I.T Ghifari</span>
        <span>Prediksi model untuk keperluan akademik</span>
      </div>
      </main><dialog aria-labelledby="help-title"></dialog>`
    if($(".plot")){
      plotObserver=new ResizeObserver(()=>drawChart(i))
      plotObserver.observe($(".plot"))
      drawChart(i)
    }
  }
  root.onchange=event=>{
    if(event.target.id==="target"){
      if(event.target.validity.valid) changeTarget(event.target.value)
      else event.target.reportValidity()
      return
    }
    if(event.target.id==="model"){
      model=event.target.value
      if(page==="future") render()
      else $(".forecast").outerHTML=forecastCard(page==="overview"?last:sim)
      if(page==="simulation") $("#details").innerHTML=comparison()
      $("#model").focus({preventScroll:true})
    }
    if(event.target.id==="simulation"){
      sim=Number(event.target.value)
      render()
      $("#simulation").focus({preventScroll:true})
    }
  }
  root.onclick=event=>{
    if(event.target.id==="target" && event.target.showPicker){
      try { event.target.showPicker() } catch {}
      return
    }
    const button=event.target.closest("button")
    if(!button || button.disabled) return
    const d=button.dataset
    if(d.page){if(d.page==="future" && page==="overview") target=upcoming[0];projOffset=0;page=d.page;render();root.scrollIntoView({block:"start"})}
    if(d.step){sim+=Number(d.step);render()}
    if("jump" in d){
      page=page==="future"?"simulation":"future"
      if(page==="simulation") sim=last-5
      render()
    }
    if(d.day) changeTarget(dayISO(target,Number(d.day)))
    if(d.target) changeTarget(d.target)
    if(d.proj){
      projOffset+=Number(d.proj)
      $("#details").innerHTML=futureTable()
    }
    if(d.help) openHelp(d.help)
    if("close" in d) $("dialog").close()
    if("themeSwitch" in d){
      theme=theme==="dark"?"light":"dark"
      root.dataset.theme=theme
      button.innerHTML=icon(theme==="light"?"moon":"sun",20)
      try {localStorage.setItem("rupiahlens-theme",theme)} catch {}
    }
    if(d.period){
      period=d.period
      root.querySelectorAll("[data-period]").forEach(b=>b.setAttribute("aria-pressed",String(b===button)))
      drawChart(page==="overview"?last:sim)
    }
    if("history" in d || d.offset){
      if(d.offset) offset+=Number(d.offset)
      else {expanded=!expanded;offset=0}
      $("#details").innerHTML=historyTable()
      if(expanded) $("#details").scrollIntoView({behavior:"smooth",block:"start"})
    }
    if(d.download) download(d.download)
  }
  render()
  return ()=>{plotObserver?.disconnect();root.onclick=null;root.onchange=null}
}
