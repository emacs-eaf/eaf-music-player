<template>
  <div
    class="panel"
    :style="{ 'background': backgroundColor }">
    <div class="coverBox">
      <img
        v-if="currentCover !== ''"
        class="cover"
        :src="currentCover"/>
    </div>
    <div
      class="info"
      :style="{ 'color': foregroundColor }">
      <div>
        {{ trackName }}
      </div>
      <div>
        {{ trackArtist }}
      </div>
    </div>
    <div
      class="control"
      :style="{ 'color': foregroundColor }">
      <img
        class="repeat"
        :style="{ 'color': foregroundColor }"
        :src="fileIconPath(playOrderIcon)"
        @click="togglePlayOrder"
      />
      <img
        class="backward"
        :style="{ 'color': foregroundColor }"
        :src="fileIconPath(stepBackwardIcon)"
        @click="playPrev"
      />
      <img
        class="play"
        :style="{ 'color': foregroundColor }"
        :src="fileIconPath(playIcon)"
        @click="togglePlayStatus"
      />
      <img
        class="forward"
        :style="{ 'color': foregroundColor }"
        :src="fileIconPath(stepForwardIcon)"
        @click="playNext"
      />
      <div class="current-time">
        {{ currentTime }}
      </div>
      /
      <div class="duration">
        {{ duration }}
      </div>
    </div>
    <div class="visual">
      <audio id="audio" ref="player">
        <source :src="audioSource">
      </audio>
      <div id="audio-visual">
      </div>
    </div>
  </div>
</template>

<script>
 import { markRaw } from "vue";
 import { mapState, mapGetters } from "vuex";
 import AudioMotionAnalyzer from 'audiomotion-analyzer';

 export default {
   name: 'PlaybackPanel',
   emits: ['getCurrentTime'],
   data() {
     return {
       audioSource: "",
       playbackAttempt: 0,
       currentTime: "",
       currentCover: "",
       iconCacheDir: "",
       coverCacheDir: "",
       pathSep: "",
       duration: "",
       backgroundColor: "",
       foregroundColor: "",
       /* Download icon from https://www.iconfont.cn/collections/detail?spm=a313x.7781069.0.da5a778a4&cid=18739 */
       stepBackwardIcon: "step-backward",
       stepForwardIcon: "step-forward",
       playIcon: "play-circle",
       playOrderIcon: "list",
       iconKey: 1,
       audioMotion: null,
     }
   },
   computed: {
     ...mapState([
       "trackName",
       "trackArtist",
       "playSource",
       "displaySource",
       "localCurrentTrackIndex",
       "localTrackInfos",
       "cloudCurrentTrackIndex",
       "cloudTrackInfos",
       "cloudSwitchingPlaylist",
       "settings",
     ]),
     ...mapGetters([
       "currentPlayTrackKey",
       "isLocalPlaySource",
     ])
   },
   watch: {
     localTrackInfos: function() {
       if (this.isLocalPlaySource && this.localTrackInfos.length > 0) {
         if (this.localCurrentTrackIndex != -1) {
           this.playTrack(this.localCurrentTrackIndex);
         } else {
           this.handlePlayFinish();
         }
       }
     },
     currentTime: function(newVal) {
       this.$emit('getCurrentTime', newVal);
     }
   },
   mounted() {
     window.initPanel = this.initPanel;
     window.forward = this.forward;
     window.backward = this.backward;
     window.playNext = () => {
       this.$store.commit('setPlaySource', this.displaySource);
       this.playNext();
     };
     window.playPrev = () => {
       this.$store.commit('setPlaySource', this.displaySource);
       this.playPrev();
     };
     window.playRandom = () => {
       this.$store.commit('setPlaySource', this.displaySource);
       this.playRandom();
     };
     window.togglePlayStatus = this.togglePlayStatus;
     window.togglePlayOrder = this.togglePlayOrder;
     window.updateCover = this.updateCover;
     window.updateLyric = this.updateLyric;
     window.updateLyricColor = this.updateLyricColor;
     window.setAudioMotion = this.setAudioMotion;

     // cloud
     window.cloudUpdateTrackInfos = this.cloudUpdateTrackInfos;
     window.cloudUpdateLoginState = this.cloudUpdateLoginState;
     window.cloudUpdateLoginQr = this.cloudUpdateLoginQr;
     window.cloudUpdateTrackAudioSource = this.cloudUpdateTrackAudioSource;
     window.cloudUpdatePlaylists = this.cloudUpdatePlaylists;

     // settings
     window.loadSettings = this.loadSettings;

     this.audioMotion = markRaw(new AudioMotionAnalyzer(
       document.getElementById('audio-visual'),
       {
         source: document.getElementById('audio')
       }
     ))

     let that = this;
     this.$refs.player.addEventListener("ended", this.handlePlayFinish);
     this.$refs.player.addEventListener('timeupdate', () => {
       that.currentTime = that.formatTime(that.$refs.player.currentTime);
       that.duration = that.formatTime(that.$refs.player.duration);
     });
     this.$refs.player.addEventListener("error", this.handlePlayError);

     // fix `net::ERR_NAME_NOT_RESOLVED` error
     // https://stackoverflow.com/questions/36512573/catching-neterr-name-not-resolved-for-fixing-bad-img-links
     window.addEventListener('error', function(e) {
       var sourceId = e.target.parentNode?.id;
       if (sourceId == "audio" && that.audioSource.startsWith('http')) {
          console.log(`audio player error caught, try again, audio source: ${that.audioSource}`);
          that.playAgain();
       }
     }, true);
   },
   methods: {
     updateCover(url) {
       var dynamicallyId = new Date();
       var src = url + "?cache=" + dynamicallyId;
       this.currentCover = src;
       this.$store.commit("updateCover", src);
     },

     updateLyricColor(color) {
       this.$store.commit("updateLyricColor", color);
     },

     updateLyric(lyric) {
       lyric = decodeURIComponent(escape(window.atob(lyric)))
       let lines = lyric.split('\n');
       let newLyric = [];
       lines.forEach((line, index) => {
         let newLine = {};
         if (!line) {
           return ;
         }
         let pattern = /\[\S*\]/g;
         let time = line.match(pattern)[0];
         let lineLyric = line.replace(time, '');
         time = time.replace(/\[/, '');
         time = time.replace(/\]/, '');
         newLine.index = index;
         newLine.time = time;
         newLine.content = lineLyric.trim();
         if (newLine.content == '') {
           newLine.content = "~";
         }
         newLine.second = (time.split(":")[0] * 60 + parseFloat(time.split(":")[1])).toFixed(0);
         newLyric.push(newLine);
       })
       this.$store.commit("updateLyric", newLyric);
     },

     setAudioMotion(colorList) {
       if (colorList.length === 0) {
         colorList = [this.foregroundColor];
       }

       const options = {
         bgColor: '#011a35', // background color (optional) - defaults to '#111'
         dir: 'h',           // add this property to create a horizontal gradient (optional)
         colorStops: colorList
       }
       this.audioMotion.registerGradient( 'myGradient', options );

       this.audioMotion.setOptions({
         showBgColor: true,
         overlay: true,
         bgAlpha: 0,
         showScaleX: false,
         gradient: 'myGradient',
         mode: 2
       })

       this.audioMotion.setCanvasSize(460, 88)
     },

     togglePlayOrder() {
       if (this.playOrderIcon === "list") {
         this.playOrderIcon = "random";
       } else if (this.playOrderIcon === "random") {
         this.playOrderIcon = "repeat";
       } else if (this.playOrderIcon === "repeat") {
         this.playOrderIcon = "list";
       }

       // update play mode
       window.pyobject.vue_update_play_mode(this.playOrderIcon)
     },

     handlePlayFinish() {
       if (this.playOrderIcon === "list") {
         this.playNext();
       } else if (this.playOrderIcon === "random") {
         this.playRandom();
       } else if (this.playOrderIcon === "repeat") {
         this.playAgain();
       }
     },

     handlePlayError() {
       // https://developer.mozilla.org/en-US/docs/Web/API/MediaError/message
       var errcode = this.$refs.player.error?.code;
       console.log(`handle player error, audio source: ${this.audioSource}, code: ${errcode}`);
       switch(errcode) {
         case MediaError.MEDIA_ERR_ABORTED: {
           break;
         }
         case MediaError.MEDIA_ERR_NETWORK: {
           this.playAgain();
           break;
         }
         case MediaError.MEDIA_ERR_DECODE: {
           this.playNext();
           break;
         }
         case MediaError.MEDIA_ERR_SRC_NOT_SUPPORTED: {
           this.playNext();
           break;
         }
       }
     },

     initPanel(backgroundColor, foregroundColor, iconCacheDir, coverCacheDir, pathSep, defaultCoverPath) {
       this.backgroundColor = backgroundColor;
       this.foregroundColor = foregroundColor;
       this.iconCacheDir = iconCacheDir;
       this.coverCacheDir = coverCacheDir;
       this.pathSep = pathSep;
       this.currentCover = defaultCoverPath;
       this.iconKey = new Date();
       this.setAudioMotion([this.foregroundColor]);
     },
     
     fileIconPath(iconFile) {
       return this.iconCacheDir + this.pathSep + iconFile + ".svg" + "?cache=" + this.iconKey;
     },

     getBarColors() {
       return [this.backgroundColor, this.foregroundColor, this.foregroundColor]
     },

     formatTime(seconds) {
       if (isNaN(seconds)) {
         return "00:00"
       } else {
         var minutes = Math.floor(seconds / 60);
         minutes = (minutes >= 10) ? minutes : "0" + minutes;
         seconds = Math.floor(seconds % 60);
         seconds = (seconds >= 10) ? seconds : "0" + seconds;
         return minutes + ":" + seconds;
       }
     },

     forward() {
       this.$refs.player.currentTime += 10;
     },

     backward() {
       this.$refs.player.currentTime -= 10;
     },

     async startPlayback() {
       const attempt = ++this.playbackAttempt;
       try {
         await this.$refs.player.play();
         if (attempt === this.playbackAttempt) this.playIcon = "pause-circle";
       } catch {
         // Qt may reject autoplay. Leave the current file ready for a manual retry.
         if (attempt === this.playbackAttempt) this.playIcon = "play-circle";
       }
     },

     togglePlayStatus() {
       // While a cloud file is being cached the media element still holds the old track.
       if (!this.audioSource) return;
       if (this.$refs.player.paused) {
         this.startPlayback();
       } else {
         this.playbackAttempt++;
         this.$refs.player.pause();
         this.playIcon = "play-circle";
       }
     },

     playAudioSource(source) {
       const attempt = ++this.playbackAttempt;
       this.audioSource = source || "";
       const player = this.$refs.player;
       this.playIcon = "play-circle";
       if (!source) {
         player.pause();
         return;
       }

       // Wait for Vue to update <source> before loading the selected track.
       this.$nextTick(() => {
         if (attempt !== this.playbackAttempt) return;
         player.load();
         this.startPlayback();
       });
     },

     playTrack(index) {
       var track;
       if (this.isLocalPlaySource) {
         track = this.localTrackInfos[index];
         this.$store.commit('updateLocalCurrentTrackIndex', index);
       } else {
         track = this.cloudTrackInfos[index];
         this.$store.commit('updateCloudCurrentTrackIndex', index);
       }
       if (track !== undefined) {
         this.$store.commit('updatePlayTrackInfo', track);
         this.currentCover = "";
         this.playAudioSource(track.path);
         window.pyobject.vue_update_current_track(this.playSource,
                                                  this.currentPlayTrackKey);
       } else {
         console.log(`play track index: ${index} failed`);
       }
     },

     playPrev() {
       var currentIndex;
       var total;
       if (this.isLocalPlaySource) {
         currentIndex = this.localCurrentTrackIndex;
         total = this.localTrackInfos.length;
       } else {
         currentIndex = this.cloudCurrentTrackIndex;
         total = this.cloudTrackInfos.length;
       }
       if (currentIndex > 0) {
         currentIndex -= 1;
       } else {
         currentIndex = total -1;
       }
       this.playTrack(currentIndex);
     },

     playNext() {
       var currentIndex;
       var total;
       if (this.isLocalPlaySource) {
         currentIndex = this.localCurrentTrackIndex;
         total = this.localTrackInfos.length;
       } else {
         currentIndex = this.cloudCurrentTrackIndex;
         total = this.cloudTrackInfos.length;
       }
       if (currentIndex < total - 1) {
         currentIndex += 1;
       } else {
         currentIndex = 0;
       }
       this.playTrack(currentIndex);
     },

     playRandom() {
       var total;
       if (this.isLocalPlaySource) {
         total = this.localTrackInfos.length;
       } else {
         total = this.cloudTrackInfos.length;
       }
       if (total > 0) {
         this.playTrack(Math.floor(Math.random() * total));
       }
     },

     playAgain() {
       var currentIndex;
       if (this.isLocalPlaySource) {
         currentIndex = this.localCurrentTrackIndex;
       } else {
         currentIndex = this.cloudCurrentTrackIndex;
       }
       if (currentIndex == -1) {
         currentIndex = 0;
       }
       this.playTrack(currentIndex);
     },

     cloudUpdateTrackInfos(track_infos) {
       this.$store.commit("updateCloudTrackInfos", track_infos);
       if (this.cloudSwitchingPlaylist) {
         this.playTrack(0);
         this.$store.commit("updateCloudSwitchingPlaylist", false);
       }
     },

     cloudUpdateLoginQr(val) {
       this.$store.commit("updateCloudLoginQr", val);
     },

     cloudUpdateLoginState(val) {
       this.$store.commit("updateCloudLoginState", val);
     },

     cloudUpdateTrackAudioSource(val) {
       if (val) {
         this.playAudioSource(val);
       } else {
         this.playNext();
       }
     },

     cloudUpdatePlaylists(playlists) {
       console.log(`update cloud playlists, count: ${playlists.length}`);
       this.$store.commit('updateCloudPlaylists', playlists);
     },

     loadSettings(settings) {
       this.$store.commit('updateSettings', settings);
       this.playOrderIcon = settings.play_mode;
     }

   }
 }
</script>

<style scoped>
 .panel {
   position: absolute;
   bottom: 0;

   width: 100%;

   box-shadow: 0px -4px 3px rgba(30, 30, 30, 0.2);

   display: flex;
   flex-direction: row;
   align-items: center;
 }

 .coverBox {
   width: 60px;
   margin: 0;
   margin-left: 20px;
   margin-right: 20px;
 }
 
 .cover {
   width: 100%;
 }

 .info {
   width: 30%;
   user-select: none;
   overflow: hidden;
   white-space: nowrap;
   text-overflow: ellipsis;
   margin: 0;
 }

 .control {
   display: flex;
   flex-direction: row;
   align-items: center;
   justify-content: center;
 }

 .visual {
   height: 100%;
   margin: 0;
   margin-left: 20px;
   margin-right: 20px;
   width: 30%;
   height: 100%;
 }

 .backward {
   cursor: pointer;
   height: 48px;
 }

 .forward {
   cursor: pointer;
   height: 48px;
 }

 .play {
   margin-left: 10px;
   margin-right: 10px;
   cursor: pointer;
   height: 60px;
 }

 .play-order {
   margin-right: 20px;
   height: 60px;
 }

 .repeat {
   margin-right: 20px;
   height: 24px;
 }
 
 .current-time {
   margin-left: 20px;
   margin-right: 5px;
 }

 .duration {
   margin-left: 5px;
 }
</style>
