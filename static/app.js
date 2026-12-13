const API = '';
let products = [], cart = [], activeCategory = 'Tous';
const money = n => new Intl.NumberFormat('fr-FR').format(n) + ' FCFA';
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function request(path, options={}) {
  const response = await fetch(API + path, {headers:{'Content-Type':'application/json', ...(options.headers||{})}, ...options});
  const data = await response.json().catch(()=>({detail:'Réponse serveur invalide'}));
  if (!response.ok) throw new Error(data.detail || 'Une erreur est survenue');
  return data;
}
async function loadProducts(){
  try { products = await request('/api/products'); renderProducts(); renderDishMarquee(); }
  catch(e){ $('#foodGrid').innerHTML = `<p class="loading">Impossible de charger la carte. Vérifiez que le serveur est démarré.</p>`; }
}
function renderProducts(){
  const shown = activeCategory==='Tous' ? products : products.filter(p=>p.category===activeCategory);
  $('#foodGrid').innerHTML = shown.map(p=>`<article class="food-card"><div class="food-image" style="background-image:url('${esc(p.image_url)}')"><span class="food-category">${esc(p.category)}</span></div><div class="food-info"><h3>${esc(p.name)}</h3><p>${esc(p.description)}</p><div class="food-bottom"><span class="price">${money(p.price)}</span><button class="add-btn" data-add="${p.id}" aria-label="Ajouter ${esc(p.name)}">+</button></div></div></article>`).join('') || '<p class="loading">Aucun plat dans cette catégorie.</p>';
  document.querySelectorAll('[data-add]').forEach(b=>b.addEventListener('click',()=>addToCart(Number(b.dataset.add))));
  startMenuAutoScroll();
}

let menuScrollTimer=null;
function startMenuAutoScroll(){
  const grid=$('#foodGrid');
  if(!grid)return;
  if(menuScrollTimer)clearInterval(menuScrollTimer);
  let paused=false;
  grid.onmouseenter=()=>paused=true;
  grid.onmouseleave=()=>paused=false;
  grid.ontouchstart=()=>{paused=true};
  grid.ontouchend=()=>{setTimeout(()=>paused=false,1800)};
  menuScrollTimer=setInterval(()=>{
    if(paused || activeCategory!=='Tous' || grid.scrollWidth<=grid.clientWidth+8)return;
    const max=grid.scrollWidth-grid.clientWidth;
    if(grid.scrollLeft>=max-3)grid.scrollTo({left:0,behavior:'smooth'});
    else grid.scrollLeft+=1;
  },24);
}
function renderDishMarquee(){
  const track=$('#dishMarqueeTrack');
  if(!track || !products.length)return;
  // Reuse the existing catalogue: the original six dishes, names and prices remain unchanged.
  const featured=products.filter(p=>p.category==='Plats sénégalais' || p.category==='Dîner & grillades');
  const cards=featured.map(p=>`<article class="dish-tile"><img src="${esc(p.image_url)}" alt="${esc(p.name)}" loading="lazy"><div class="dish-tile-info"><h3>${esc(p.name)}</h3><div class="dish-tile-meta"><span>${esc(p.category)}</span><strong>${money(p.price)}</strong></div></div></article>`).join('');
  // Two identical sequences create a continuous, automatic left-to-right marquee.
  track.innerHTML=cards+cards;
}
function addToCart(id){const p=products.find(x=>x.id===id);if(!p)return;const line=cart.find(x=>x.id===id);line?line.quantity++:cart.push({id:p.id,name:p.name,price:p.price,quantity:1});renderCart();toast('Plat ajouté au panier');}
function changeQty(id,delta){const line=cart.find(x=>x.id===id);if(!line)return;line.quantity+=delta;if(line.quantity<=0)cart=cart.filter(x=>x.id!==id);renderCart();}
function total(){return cart.reduce((s,x)=>s+x.price*x.quantity,0)}
function renderCart(){
 $('#cartCount').textContent=cart.reduce((s,x)=>s+x.quantity,0);$('#cartTotal').textContent=money(total());$('#modalTotal').textContent=money(total());
 $('#checkoutOrderItems').innerHTML=cart.length?cart.map(x=>`<div class="checkout-item"><span>${esc(x.name)} × ${x.quantity}</span><b>${money(x.price*x.quantity)}</b></div>`).join(''):'<p>Aucun plat sélectionné.</p>';$('#checkoutSummaryTotal').textContent=money(total());
 $('#cartItems').innerHTML=cart.length?cart.map(x=>`<div class="cart-line"><div><b>${esc(x.name)}</b><small>${money(x.price)} × ${x.quantity}</small></div><div class="qty"><button data-minus="${x.id}">−</button><b>${x.quantity}</b><button data-plus="${x.id}">+</button></div></div>`).join(''):'<p class="empty">Votre panier est encore vide.<br>Ajoutez un plat pour commencer.</p>';
 document.querySelectorAll('[data-minus]').forEach(b=>b.onclick=()=>changeQty(Number(b.dataset.minus),-1));document.querySelectorAll('[data-plus]').forEach(b=>b.onclick=()=>changeQty(Number(b.dataset.plus),1));
}
function toast(message){const t=$('#toast');t.textContent=message;t.classList.add('show');setTimeout(()=>t.classList.remove('show'),2400)}
$('#filters').addEventListener('click',e=>{const b=e.target.closest('[data-category]');if(!b)return;activeCategory=b.dataset.category;document.querySelectorAll('.filter').forEach(x=>x.classList.toggle('active',x===b));renderProducts()});
$('#checkoutBtn').onclick=()=>{if(!cart.length){toast('Ajoutez d’abord un plat à votre panier.');return}$('#checkoutModal').classList.add('open');$('#checkoutModal').setAttribute('aria-hidden','false');renderPaymentInstructions()};
function renderPaymentInstructions(){const method=document.querySelector('[name=payment_method]').value;const box=$('#paymentInstructions');if(!box)return;if(method==='wave'){box.innerHTML='<strong>Wave — paiement par QR Code</strong><p>Scannez le QR Code avec votre application Wave. Après paiement, conservez la preuve et la référence de commande. Le restaurant vérifiera le règlement avant de marquer la commande comme payée.</p><img src="/static/assets/wave_qr.png" alt="QR Code Wave fourni">'}else if(method==='orange_money'){box.innerHTML='<strong>Orange Money</strong><p>Envoyez le montant au numéro <strong>77 282 92 34</strong>. Conservez le SMS de confirmation et communiquez la référence de commande au restaurant. Le paiement sera vérifié manuellement.</p>'}else{box.innerHTML='<strong>Espèces</strong><p>Le règlement sera effectué au restaurant. La commande reste à confirmer par l’équipe.</p>'}}
document.querySelector('[name=payment_method]').addEventListener('change',renderPaymentInstructions);
function closeModal(){$('#checkoutModal').classList.remove('open');$('#checkoutModal').setAttribute('aria-hidden','true')}
$('#closeModal').onclick=closeModal;$('#checkoutModal').addEventListener('click',e=>{if(e.target.id==='checkoutModal')closeModal()});
$('#orderForm').addEventListener('submit',async e=>{e.preventDefault();const f=new FormData(e.target);const table=f.get('table_number');const payload={customer_name:f.get('customer_name'),phone:f.get('phone'),order_type:f.get('order_type'),table_number:table?Number(table):null,payment_method:f.get('payment_method'),notes:f.get('notes'),items:cart.map(x=>({product_id:x.id,quantity:x.quantity}))};const msg=$('#orderMessage');msg.textContent='Envoi en cours…';try{const result=await request('/api/orders',{method:'POST',body:JSON.stringify(payload)});msg.textContent=`Commande #${result.id} enregistrée. Le restaurant doit la confirmer. Paiement : à vérifier.`;cart=[];renderCart();e.target.reset();setTimeout(closeModal,2600)}catch(err){msg.textContent=err.message}});
$('#reservationForm').addEventListener('submit',async e=>{e.preventDefault();const f=new FormData(e.target);const payload=Object.fromEntries(f.entries());payload.guests=Number(payload.guests);const msg=$('#reservationMessage');msg.textContent='Envoi…';try{const result=await request('/api/reservations',{method:'POST',body:JSON.stringify(payload)});msg.textContent=result.message;e.target.reset()}catch(err){msg.textContent=err.message}});
$('#menuToggle').onclick=()=>$('#mainNav').classList.toggle('open');document.querySelectorAll('#mainNav a').forEach(a=>a.onclick=()=>$('#mainNav').classList.remove('open'));
$('#year').textContent=new Date().getFullYear();
const params=new URLSearchParams(location.search);const table=params.get('table');if(table){const field=document.querySelector('[name="table_number"]');if(field)field.value=table;const type=document.querySelector('[name="order_type"]');if(type)type.value='sur_place'}
loadProducts();renderCart();

// Défilement fluide de la carte : boutons, molette et glissement tactile.
const foodRail = $('#foodGrid');
$('#menuPrev')?.addEventListener('click',()=>foodRail.scrollBy({left:-Math.max(280,foodRail.clientWidth*.82),behavior:'smooth'}));
$('#menuNext')?.addEventListener('click',()=>foodRail.scrollBy({left:Math.max(280,foodRail.clientWidth*.82),behavior:'smooth'}));
foodRail?.addEventListener('wheel',e=>{if(Math.abs(e.deltaY)>Math.abs(e.deltaX)){e.preventDefault();foodRail.scrollBy({left:e.deltaY,behavior:'auto'})}},{passive:false});

// Administration affichée dans une fenêtre intégrée, sur le même domaine.
const adminOverlay=$('#adminOverlay');$('#openAdmin')?.addEventListener('click',()=>{adminOverlay.classList.add('open');adminOverlay.setAttribute('aria-hidden','false');document.body.style.overflow='hidden'});$('#closeAdmin')?.addEventListener('click',()=>{adminOverlay.classList.remove('open');adminOverlay.setAttribute('aria-hidden','true');document.body.style.overflow=''});
