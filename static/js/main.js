// Main JS file
document.addEventListener('DOMContentLoaded', () => {
    
    // Welcome popup logic
    const welcomePopup = document.getElementById('welcomePopup');
    if (welcomePopup) {
        setTimeout(() => {
            welcomePopup.style.opacity = '0';
            setTimeout(() => welcomePopup.remove(), 500);
        }, 5000);
    }

    // Slider logic
    let currentSlide = 0;
    const slides = document.querySelectorAll('.slide');
    if (slides.length > 0) {
        setInterval(() => {
            slides[currentSlide].classList.remove('active');
            currentSlide = (currentSlide + 1) % slides.length;
            slides[currentSlide].classList.add('active');
        }, 3000);
    }
    
    // Notification Dropdown Toggle
    const notifBtn = document.getElementById('notificationBtn');
    const notifDropdown = document.getElementById('notificationsDropdown');
    if (notifBtn && notifDropdown) {
        notifBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            notifDropdown.style.display = notifDropdown.style.display === 'block' ? 'none' : 'block';
            if (notifDropdown.style.display === 'block') {
                fetchNotificationsList();
            }
        });
        
        document.addEventListener('click', () => {
            notifDropdown.style.display = 'none';
        });
        
        notifDropdown.addEventListener('click', (e) => {
            e.stopPropagation();
        });
        
        // Mark all read
        const markReadBtn = document.getElementById('markRead');
        if (markReadBtn) {
            markReadBtn.addEventListener('click', () => {
                fetch('/api/notifications/read', {method: 'POST'}).then(() => {
                    const badge = document.getElementById('notificationBadge');
                    if (badge) { badge.style.display = 'none'; badge.textContent = '0'; }
                    const list = document.getElementById('notifList');
                    if (list) list.innerHTML = '<p style="padding:15px; text-align:center; color:var(--text-muted);">All caught up!</p>';
                });
            });
        }
    }

    // Fetch notifications count and list
    function fetchNotificationsCount() {
        fetch('/api/notifications')
            .then(r => r.json())
            .then(data => {
                const badge = document.getElementById('notificationBadge');
                if (badge) {
                    if (data.notifications && data.notifications.length > 0) {
                        badge.textContent = data.notifications.length;
                        badge.style.display = 'inline-block';
                    } else {
                        badge.style.display = 'none';
                    }
                }
            }).catch(() => {});
    }
    
    function fetchNotificationsList() {
        fetch('/api/notifications')
            .then(r => r.json())
            .then(data => {
                const list = document.getElementById('notifList');
                if (!list) return;
                list.innerHTML = '';
                if (data.notifications && data.notifications.length > 0) {
                    data.notifications.forEach(n => {
                        const a = document.createElement('a');
                        a.href = n.link || '#';
                        a.style.cssText = 'display:block; padding:10px 15px; border-bottom:1px solid rgba(255,255,255,0.05); font-size:0.85rem; color:inherit; text-decoration:none; transition:background 0.2s;';
                        a.onmouseenter = () => a.style.background = 'rgba(119,0,255,0.08)';
                        a.onmouseleave = () => a.style.background = '';
                        a.innerHTML = `<span style="display:flex;align-items:flex-start;gap:8px;"><i class="fa-solid fa-bell" style="color:var(--accent-purple);margin-top:2px;font-size:0.75rem;flex-shrink:0;"></i><span>${n.message}</span></span>`;
                        list.appendChild(a);
                    });
                } else {
                    list.innerHTML = '<p style="padding:15px; text-align:center; color:var(--text-muted);">No new notifications</p>';
                }
            });
    }

    // Chat unread badge
    function fetchChatBadge() {
        fetch('/api/unread_count')
            .then(r => r.json())
            .then(data => {
                const badge = document.getElementById('chatBadge');
                if (badge) {
                    if (data.count > 0) {
                        badge.textContent = data.count;
                        badge.style.display = 'inline-block';
                    } else {
                        badge.style.display = 'none';
                    }
                }
            }).catch(() => {});
    }

    // Initial fetch + polling every 10s
    fetchNotificationsCount();
    fetchChatBadge();
    setInterval(fetchNotificationsCount, 10000);
    setInterval(fetchChatBadge, 10000);

    // Global Search Logic with Recent History
    const searchInput = document.getElementById('searchInput');
    const searchResults = document.getElementById('searchResults');
    
    if (searchInput && searchResults) {
        let debounceTimer;
        const HISTORY_KEY = 'levelup_search_history';
        const MAX_HISTORY = 6;
        
        function getSearchHistory() {
            try { return JSON.parse(localStorage.getItem(HISTORY_KEY)) || []; }
            catch { return []; }
        }
        
        function addToHistory(user) {
            let history = getSearchHistory();
            history = history.filter(h => h.uid !== user.uid);
            history.unshift(user);
            if (history.length > MAX_HISTORY) history = history.slice(0, MAX_HISTORY);
            localStorage.setItem(HISTORY_KEY, JSON.stringify(history));
        }
        
        function showRecentHistory() {
            const history = getSearchHistory();
            if (history.length === 0) return;
            searchResults.innerHTML = '';
            
            const header = document.createElement('div');
            header.style.cssText = 'padding:8px 15px; font-size:0.75rem; color:var(--text-muted); display:flex; justify-content:space-between; align-items:center;';
            header.innerHTML = '<span>RECENT SEARCHES</span><span style="cursor:pointer; color:var(--accent-purple);" onclick="localStorage.removeItem(\'levelup_search_history\'); document.getElementById(\'searchResults\').style.display=\'none\';">Clear</span>';
            searchResults.appendChild(header);
            
            history.forEach(user => {
                const div = document.createElement('a');
                div.href = `/user/${user.uid}`;
                div.className = 'search-result-item';
                div.style.textDecoration = 'none';
                div.style.color = 'inherit';
                div.innerHTML = `
                    <div style="width:30px; height:30px; background:#333; border-radius:50%; display:flex; align-items:center; justify-content:center; overflow:hidden;">
                        ${user.profile_pic ? `<img src="/static/uploads/${user.profile_pic}">` : `<i class="fa-solid fa-user" style="font-size:0.8rem;"></i>`}
                    </div>
                    <div>
                        <div style="font-weight:bold;">${user.username}</div>
                        <div style="font-size:0.8rem; color:var(--text-muted);">${user.uid}</div>
                    </div>
                `;
                searchResults.appendChild(div);
            });
            searchResults.style.display = 'block';
        }
        
        // Show history on focus when empty
        searchInput.addEventListener('focus', () => {
            if (searchInput.value.trim().length < 2) showRecentHistory();
        });
        
        searchInput.addEventListener('input', (e) => {
            clearTimeout(debounceTimer);
            const query = e.target.value.trim();
            
            if (query.length < 2) {
                showRecentHistory();
                return;
            }
            
            debounceTimer = setTimeout(() => {
                fetch(`/search?q=${encodeURIComponent(query)}`)
                    .then(res => res.json())
                    .then(data => {
                        searchResults.innerHTML = '';
                        let hasResults = false;
                        
                        if (data.users && data.users.length > 0) {
                            hasResults = true;
                            const userHeader = document.createElement('div');
                            userHeader.style.padding = '5px 15px';
                            userHeader.style.fontSize = '0.8rem';
                            userHeader.style.color = 'var(--accent-purple)';
                            userHeader.textContent = 'PLAYERS';
                            searchResults.appendChild(userHeader);
                            
                            data.users.forEach(user => {
                                const div = document.createElement('a');
                                div.href = `/user/${user.uid}`;
                                div.className = 'search-result-item';
                                div.style.textDecoration = 'none';
                                div.style.color = 'inherit';
                                div.innerHTML = `
                                    <div style="width:30px; height:30px; background:#333; border-radius:50%; display:flex; align-items:center; justify-content:center; overflow:hidden;">
                                        ${user.profile_pic ? `<img src="/static/uploads/${user.profile_pic}">` : `<i class="fa-solid fa-user" style="font-size:0.8rem;"></i>`}
                                    </div>
                                    <div>
                                        <div style="font-weight:bold;">${user.username}</div>
                                        <div style="font-size:0.8rem; color:var(--text-muted);">${user.uid}</div>
                                    </div>
                                `;
                                // Save to history on click
                                div.addEventListener('click', () => addToHistory(user));
                                searchResults.appendChild(div);
                            });
                        }
                        
                        if (data.tournaments && data.tournaments.length > 0) {
                            hasResults = true;
                            const tourHeader = document.createElement('div');
                            tourHeader.style.padding = '5px 15px';
                            tourHeader.style.fontSize = '0.8rem';
                            tourHeader.style.color = 'var(--accent-green)';
                            tourHeader.textContent = 'TOURNAMENTS';
                            searchResults.appendChild(tourHeader);
                            
                            data.tournaments.forEach(t => {
                                const div = document.createElement('a');
                                div.href = `/tournament/${t.id}`;
                                div.className = 'search-result-item';
                                div.style.textDecoration = 'none';
                                div.style.color = 'inherit';
                                div.innerHTML = `
                                    <i class="fa-solid fa-trophy" style="color:gold;"></i>
                                    <div>
                                        <div style="font-weight:bold;">${t.name}</div>
                                    </div>
                                `;
                                searchResults.appendChild(div);
                            });
                        }
                        
                        if (!hasResults) {
                            searchResults.innerHTML = '<div style="padding:15px; color:var(--text-muted); text-align:center;">No results found</div>';
                        }
                        
                        searchResults.style.display = 'block';
                    });
            }, 300);
        });
        
        // Hide on outside click
        document.addEventListener('click', (e) => {
            if (!searchInput.contains(e.target) && !searchResults.contains(e.target)) {
                searchResults.style.display = 'none';
            }
        });
    }

    // Flash message auto-dismiss
    document.querySelectorAll('.flash-msg').forEach(el => {
        setTimeout(() => {
            el.style.opacity = '0';
            el.style.transform = 'translateY(-20px)';
            setTimeout(() => el.remove(), 400);
        }, 4000);
    });

});

// Global function for Tournament Join Modal
window.openJoinModal = function(tournamentId, qrPath, fee) {
    const modal = document.getElementById('joinModal');
    const form = document.getElementById('joinForm');
    const feeEl = document.getElementById('modalFee');
    const qrEl = document.getElementById('modalQR');
    
    if (modal && form) {
        form.action = `/tournament/join/${tournamentId}`;
        if (feeEl) feeEl.textContent = `₹${fee}`;
        if (qrEl) qrEl.src = `/static/uploads/${qrPath}`;
        modal.style.display = 'flex';
    }
};

// Global function for Room Details Modal
window.openRoomModal = function(roomId, roomPass) {
    const modal = document.getElementById('roomModal');
    const idEl = document.getElementById('modalRoomId');
    const passEl = document.getElementById('modalRoomPass');
    
    if (modal) {
        idEl.textContent = roomId;
        passEl.textContent = roomPass;
        modal.style.display = 'flex';
    }
};

// Global function for sharing tournament link
window.shareTournament = function(tournamentId, btnEl) {
    const link = window.location.origin + '/tournament/' + tournamentId;
    navigator.clipboard.writeText(link).then(() => {
        const icon = btnEl.querySelector('i');
        if (icon) {
            icon.className = 'fa-solid fa-check';
            btnEl.style.color = 'var(--accent-green)';
            setTimeout(() => {
                icon.className = 'fa-solid fa-share-nodes';
                btnEl.style.color = 'var(--text-muted)';
            }, 1500);
        }
    });
};

// ==================================
// Cursor Glow & Particle Trail (Issue #2)
// ==================================
(function() {
    // Only apply on non-touch devices
    if (window.matchMedia('(pointer: coarse)').matches) return;

    const glow = document.createElement('div');
    glow.className = 'cursor-glow';
    document.body.appendChild(glow);

    let mouse = { x: -100, y: -100 };
    let glowPos = { x: -100, y: -100 };

    window.addEventListener('mousemove', (e) => {
        mouse.x = e.clientX;
        mouse.y = e.clientY;
    });

    // Smooth lerp for glow position
    function tick() {
        glowPos.x += (mouse.x - glowPos.x) * 0.12;
        glowPos.y += (mouse.y - glowPos.y) * 0.12;
        glow.style.transform = `translate3d(${glowPos.x}px, ${glowPos.y}px, 0)`;
        requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);

    // Dynamic neon particle trail
    let lastTime = 0;
    window.addEventListener('mousemove', (e) => {
        const now = Date.now();
        if (now - lastTime < 30) return; // control trail density
        lastTime = now;

        const trail = document.createElement('div');
        trail.className = 'cursor-trail';
        trail.style.left = e.clientX + 'px';
        trail.style.top = e.clientY + 'px';
        
        // Cyberpunk/Gaming palette colors
        const colors = ['#7700ff', '#00ccff', '#ff0080', '#eab308', '#10b981'];
        const randomColor = colors[Math.floor(Math.random() * colors.length)];
        trail.style.background = randomColor;
        trail.style.boxShadow = `0 0 10px ${randomColor}`;

        // Random starting size
        const size = Math.floor(Math.random() * 8) + 6;
        trail.style.width = size + 'px';
        trail.style.height = size + 'px';

        document.body.appendChild(trail);

        // Transition out
        setTimeout(() => {
            trail.style.opacity = '0';
            trail.style.transform = 'translate3d(-50%, -50%, 0) scale(0.2)';
            setTimeout(() => trail.remove(), 600);
        }, 10);
    });
})();

// ==================================
// Safe Auto-Update AJAX Polling (Issue #1)
// ==================================
(function() {
    setInterval(() => {
        // Safety checks before updating
        if (location.pathname.startsWith('/chat')) return;
        if (document.activeElement && ['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) return;
        
        // Don't auto-update if a modal is visible
        const activeModal = document.querySelector('[id*="modal"][style*="display"], [id*="Modal"][style*="display"]');
        if (activeModal && !activeModal.style.display.includes('none')) return;
        
        // Fetch current page content
        fetch(location.href)
            .then(res => {
                if (!res.ok) throw new Error('Refresh failed');
                return res.text();
            })
            .then(html => {
                const parser = new DOMParser();
                const doc = parser.parseFromString(html, 'text/html');
                const newMain = doc.querySelector('main');
                const currentMain = document.querySelector('main');
                
                if (newMain && currentMain) {
                    currentMain.innerHTML = newMain.innerHTML;
                    
                    // Re-run inline script tags so dynamic components (e.g. countdowns) keep working
                    const inlineScripts = currentMain.querySelectorAll('script');
                    inlineScripts.forEach(script => {
                        const newScript = document.createElement('script');
                        if (script.src) {
                            newScript.src = script.src;
                        } else {
                            newScript.textContent = script.textContent;
                        }
                        script.parentNode.replaceChild(newScript, script);
                    });
                }
            })
            .catch(err => console.debug('Auto-refresh deferred:', err));
    }, 12000);
})();

