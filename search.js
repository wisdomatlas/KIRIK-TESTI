document.addEventListener('DOMContentLoaded', () => {
 const status = document.querySelector('#search-status');
 if (!window.PagefindUI) { status.textContent = 'Arama indeksi bulunamadı. npm run build komutunu çalıştırın.'; return; }
 try { new PagefindUI({element:'#search', showImages:false, showSubResults:false, resetStyles:false, translations:{placeholder:'Kelime veya ifade ara',clear_search:'Temizle',load_more:'Daha fazla sonuç',search_label:'Kütüphanede ara',filters_label:'Filtreler',zero_results:'[SEARCH_TERM] için sonuç bulunamadı',many_results:'[COUNT] sonuç',one_result:'1 sonuç'}}); status.textContent=''; } catch(e) { status.textContent='Arama başlatılamadı.'; console.error(e); }
});
