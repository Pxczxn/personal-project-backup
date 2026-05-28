// 硅基流动API配置

const siliconFlowConfig = {
  apiKey: 'YOUR_API_KEY', // 请替换为实际的API密钥
  baseUrl: 'https://api.siliconflow.cn/v1',
  models: {
    glm: {
      name: 'glm-4',
      displayName: 'GLM'
    },
    claude: {
      name: 'claude-3-opus-20240229',
      displayName: 'Claude'
    },
    deepseek: {
      name: 'deepseek-chat',
      displayName: 'Deepseek'
    },
    gpt: {
      name: 'gpt-3.5-turbo',
      displayName: 'GPT'
    }
  }
}

export default siliconFlowConfig