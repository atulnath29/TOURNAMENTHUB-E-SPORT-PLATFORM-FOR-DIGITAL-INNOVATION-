# Comprehensive Fix & Feature Implementation Plan

## Goal Description
Based on your feedback, we need to address several areas:
1. **UI Design & Layout:** Tone down the "neon" effects to match the sleek reference UI more closely. Fix the issue where a single game stretches to fill the whole screen. Fix slider rendering issues and ensure sliders appear on the Admin dashboard.
2. **Global Navigation:** Add a "Back" button to all pages and implement the AJAX Search function for players and tournaments.
3. **Missing Functionality:** Implement all the placeholder buttons that currently do nothing (Tournaments, Registrations, Leaderboard, Edit Profile, Manage Users/Admins).

## User Review Required
> [!IMPORTANT]
> Because you requested the remaining functions all at once, this is a large set of updates. I will perform a complete overhaul of the CSS to strictly match your reference image (sleeker dark gradients, orange/blue accents instead of bright neon purple) and implement all backend logic. Please review the proposed changes below.

## Proposed Changes

### 1. UI & Design Overhaul (`style.css` & `base.html`)
- **Back Buttons:** Add a universal "Back" button to `base.html` or page headers using `<button onclick="history.back()"><i class="fa-solid fa-arrow-left"></i> Back</button>`.
- **CSS Grid Fix:** Change `.grid-cards` from `auto-fit` to `auto-fill` (or set a `max-width` on `.card`) so if you only have 1 game, it doesn't stretch across the entire screen.
- **Reference UI Match:** Remove excessive neon glowing borders. Use the exact background colors, orange/blue gradients, and card styles from your uploaded image.
- **Slider Fix:** Ensure the slider maintains a strict aspect ratio so it renders properly on all screens. Include the slider on the Admin dashboard.

### 2. Search Functionality (`app.py` & `main.js`)
- **Backend:** Create a `/search` route that returns JSON matching `users` (by username/uid) and `tournaments` (by name).
- **Frontend:** Write JS to listen to the search input and display a dropdown list of matching results.

### 3. Owner Features (`app.py` & Templates)
- Implement `/owner/users` to view and ban/unban users.
- Implement `/owner/admins` to promote users to admins or manage existing admins.
- Implement `/owner/leaderboard` to manually update scores.

### 4. Admin Features (`app.py` & Templates)
- Implement `/admin/tournaments` with a form to **Create Tournament**.
- Implement `/admin/registrations` to view players who joined and **Approve/Reject** their payment screenshots.

### 5. User Features (`app.py` & Templates)
- Implement `/profile/edit` with a form to update WhatsApp, Instagram, In-Game Name, and Gaming IDs.
- Implement the **Join Tournament** JavaScript modal.
- Implement `/tournament/join` POST route to handle screenshot uploads when joining a tournament.

## Verification Plan
1. I will update `style.css` and the layout templates first and verify the design looks like your reference image (no more stretching, no heavy neon).
2. I will implement the Search bar and ensure it works globally.
3. I will sequentially build the Owner, Admin, and User routes and ensure all buttons navigate correctly instead of doing nothing.
