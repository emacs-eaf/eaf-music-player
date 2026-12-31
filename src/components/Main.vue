<template>
  <div id="page">
    <div class="content">
      <ContentPanel
        v-if="currentPanel === 'ContentPanel'"
        :backgroundColor="backgroundColor"
        :foregroundColor="foregroundColor"
        :style="{ 'margin-bottom': panelHeight }">
      </ContentPanel>
      <LyricPanel
        v-if="currentPanel === 'LyricPanel'"
        class="lyric-panel"
        :currentTime="currentTime"
        :foregroundColor="foregroundColor"
        :style="{ 'margin-bottom': panelHeight }">
      </LyricPanel>
      <Panel
        ref="playerPanel"
        @getCurrentTime="getCurrentTime"
        :style="{ 'height': panelHeight }">
      </Panel>
    </div>
  </div>
</template>
<script>
 import ContentPanel from './ContentPanel.vue'
 import Panel from './Panel.vue'
 import LyricPanel from './LyricPanel.vue'
 import { QWebChannel } from "qwebchannel";
 export default {
   name: 'MusicPlayer',
   provide() {
     return {
       playTrack: index => this.$refs.playerPanel.playTrack(index)
     }
   },
   components: {
     ContentPanel,
     Panel,
     LyricPanel
   },
   data() {
     return {
       panelHeight: "90px",
       currentPanel: "ContentPanel",
       currentTime: "",
       backgroundColor: "",
       foregroundColor: "",
     }
   },
   props: {
   },
   created() {
     new QWebChannel(window.qt.webChannelTransport, channel => {
       window.pyobject = channel.objects.pyobject;
     });
   },
   mounted() {
     window.initPlaylist = this.initPlaylist;
     window.changePanel = this.changePanel;
   },
   methods: {

     initPlaylist(backgroundColor, foregroundColor) {
       this.backgroundColor = backgroundColor;
       this.foregroundColor = foregroundColor;
     },

     changePanel() {
       if (this.currentPanel === "ContentPanel") {
         this.currentPanel = "LyricPanel";
       } else {
         this.currentPanel = "ContentPanel";
       }
     },

     getCurrentTime(time) {
       this.currentTime = time;
     }
   }
 }
</script>

<style scoped>
 .page {
   width: 100%;
   height: 100%;
   display: flex;
   flex-direction: column;
   align-items: center;
   justify-content: center;
   position: relative;
 }
 .content {
   width: 100%;
   height: 100%;
   overflow: hidden;
   display: flex;
   flex-direction: column;
 }
 ::-webkit-scrollbar {
   display: none;
 }
</style>
