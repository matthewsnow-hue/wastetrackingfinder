(function(){var b=document.querySelector('.menu-btn'),u=document.getElementById('navlist');if(b)b.addEventListener('click',function(){var o=u.classList.toggle('open');b.setAttribute('aria-expanded',o)});
var t=document.querySelector('.filter-toggle'),f=document.getElementById('filters');if(t&&f)t.addEventListener('click',function(){var o=f.classList.toggle('open');t.setAttribute('aria-expanded',o)});
var l=document.getElementById('list');if(!l)return;var cards=[].slice.call(l.children),q=document.getElementById('q'),c=document.getElementById('count'),n=document.getElementById('none');
function run(){var s=(q.value||'').toLowerCase().trim(),ty=[].slice.call(document.querySelectorAll('input[name=type]:checked')).map(function(x){return x.value}),pat=document.querySelector('input[name=pat]:checked'),pr=document.querySelector('input[name=price]:checked'),k=0;
cards.forEach(function(e){var ok=(!s||e.dataset.q.indexOf(s)>-1)&&(!ty.length||ty.indexOf(e.dataset.type)>-1)&&(!pat||e.dataset.pat=='1')&&(!pr||e.dataset.price=='1');e.hidden=!ok;if(ok)k++});c.textContent=k;n.hidden=k>0}
q.addEventListener('input',run);document.addEventListener('change',function(e){if(e.target.matches('.side input'))run()});})();
(function(){var a=document.querySelector('.totop');if(!a)return;var f=document.querySelector('footer'),q=false;
function u(){q=false;var h=window.innerHeight,b=20;a.classList.toggle('show',window.scrollY>=h);if(f){var r=f.getBoundingClientRect(),H=a.offsetHeight,b1=Math.max(20,h-r.top+22),b2=h-r.bottom+14;b=(b1<=h-H-90||b2<8)?b1:b2}a.style.setProperty('--totop-b',b+'px')}
addEventListener('scroll',function(){if(!q){q=true;requestAnimationFrame(u)}},{passive:true});addEventListener('resize',u);u();
a.addEventListener('click',function(e){e.preventDefault();var r=matchMedia('(prefers-reduced-motion: reduce)').matches;window.scrollTo({top:0,behavior:r?'auto':'smooth'});var m=document.querySelector('header.site .brand');if(m)m.focus({preventScroll:true})})})();
