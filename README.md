### EAF Music Player
<p align="center">
  <img width="800" src="./screenshot.png">
</p>

Music Player application for the [Emacs Application Framework](https://github.com/emacs-eaf/emacs-application-framework).

### Load application

[Install EAF](https://github.com/emacs-eaf/emacs-application-framework#install) first, then add below code in your emacs config:

```Elisp
(add-to-list 'load-path "~/.emacs.d/site-lisp/emacs-application-framework/")
(require 'eaf)
(require 'eaf-music-player)
```

### Build the frontend

Use Node.js 22.13+ (22.x) or Node.js 24+ and run `npm ci`, `npm run lint`,
then `npm run build`. EAF loads `dist/index.html` through Qt WebEngine and
rewrites its asset URLs to `file://`. Keep the production bundle as a deferred
classic script. Playback requires the Qt WebChannel supplied by EAF.

### Usage

* `eaf-open-music-player`: Open EAF music player with local directory.
* `eaf-open-cloud-music`: Open EAF music player with Netease favorite list, only for Chinese user.

### NetEase QR sign-in

Scan the code in the official NetEase Cloud Music app and confirm on your phone.
Expired or rejected codes stop polling. Choose **重新扫码** to request a new
code. If NetEase reports 8821, check the official app for verification prompts
or use its **我的客服 → 联系客服** menu. The player cannot approve a rejected
sign-in. A fresh installation starts signed out. No browser login is required.
The player can reuse its own saved login on the next start.

### Dependency List

| Package                     | Description            |
| :--------                   | :------                |
| python-pytaglib, mutagen    | Parse ID3 tag          |
| certifi, pycryptodome, rsa, | Fetch Lyrics and Cover |
| album-art                   | Fetch Lyrics           |
| Pillow                      | Parse Cover Pixel      |

### The keybinding of EAF Music Player.

| Key   | Event   |
| :---- | :------ |
| `<f12>` | open_devtools |
| `j` | js_play_next |
| `k` | js_play_prev |
| `h` | js_play_random |
| `,` | js_backward |
| `.` | js_forward |
| `SPC` | js_toggle_play_status |
| `C-n` | js_scroll_up |
| `C-p` | js_scroll_down |
| `C-v` | js_scroll_up_page |
| `M-v` | js_scroll_down_page |
| `M-<` | js_scroll_to_begin |
| `M->` | js_scroll_to_bottom |
| `g` | js_jump_to_file |
| `t` | js_toggle_play_order |
| `C-e` | js_sort_by_title |
| `C-t` | js_sort_by_artist |
| `C-m` | js_sort_by_album |
| `C-l` | js_change_panel |
| `C-u` | js_toggle_play_source |
| `C-s` | search_text_forward |
| `C-r` | search_text_backward |
| `F` | open_link |
| `e` | edit_tag_info |
| `s` | show_tag_info |
| `T` | convert_tag_coding |
| `r` | refresh_cloud_tracks |
| `p` | js_playlist_prev |
| `n` | js_playlist_next |
| `C-S-n` | js_scroll_playlist_up |
| `C-S-p` | js_scroll_playlist_down |
