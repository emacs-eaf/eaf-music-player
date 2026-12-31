<template>
  <div class="login">
    <div class="login-card">
      <h3>扫码登录</h3>
      <p v-if="error" role="alert">{{ error }}</p>
      <div v-show="!error">
        <canvas v-show="cloudLoginQr" ref="canvas" aria-label="网易云音乐登录二维码"></canvas>
        <p role="status">{{ statusText }}</p>
      </div>
      <button v-if="error" type="button" @click="retry">重新扫码</button>
    </div>
  </div>
</template>

<script>
import QRCode from 'qrcode'
import { mapState } from 'vuex'

export default {
  name: 'CloudLogin',
  data() {
    return { localError: '' }
  },
  computed: {
    ...mapState(['cloudLoginQr', 'cloudLoginStatus', 'cloudLoginError']),
    error() {
      return this.localError || this.cloudLoginError
    },
    statusText() {
      switch (this.cloudLoginStatus) {
        case 'waiting': return '请使用网易云音乐 App 扫码。'
        case 'confirm': return '已扫码，请在手机上确认登录。'
        case 'verifying': return '正在确认登录结果…'
        default: return '正在获取二维码…'
      }
    }
  },
  watch: {
    cloudLoginQr(url) {
      if (!url) return
      QRCode.toCanvas(this.$refs.canvas, url, {
        errorCorrectionLevel: 'H', width: 165, color: { dark: '#333333', light: '#fff' }
      }).catch(() => {
        if (this.cloudLoginQr === url) {
          this.localError = '二维码显示失败，请重新扫码。'
          window.pyobject?.vue_cancel_cloud_login()
        }
      })
    }
  },
  mounted() {
    if (!this.error) this.retry()
  },
  beforeUnmount() {
    window.pyobject?.vue_cancel_cloud_login()
    this.$store.commit('updateCloudLoginQr', { error: this.cloudLoginError })
  },
  methods: {
    retry() {
      if (!window.pyobject) {
        this.localError = '播放器尚未连接，请稍后重试。'
        return
      }
      this.localError = ''
      window.pyobject.vue_start_cloud_login()
    }
  }
}
</script>

<style scoped>
.login {
  display: flex;
  width: 100%;
  height: 100%;
  overflow: auto;
}
.login-card {
  box-sizing: border-box;
  width: 320px;
  max-width: 100%;
  padding: 16px;
  margin: auto;
  background: #fff;
  color: #333;
  border-radius: 5px;
  box-shadow: 2px 2px 2px #bbb;
  text-align: center;
}
h3, p {
  margin: 0 0 10px;
}
p {
  font-size: 14px;
  line-height: 1.5;
}
button {
  color: #fff;
  padding: 6px 10px;
  margin: 3px;
  background: #397727;
  border: 1px solid #315f22;
  border-radius: 5px;
  cursor: pointer;
}
</style>
