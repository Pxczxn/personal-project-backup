// 硅基流动API调用模块
import axios from 'axios'

// 创建axios实例
const createSiliconFlowClient = (apiKey, baseUrl) => {
  return axios.create({
    baseURL: baseUrl || 'https://api.siliconflow.cn/v1',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${apiKey}`
    }
  })
}

// 模型配置
const models = {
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

// 从本地存储获取API配置
const getApiConfig = () => {
  const savedConfig = localStorage.getItem('apiConfig')
  if (savedConfig) {
    return JSON.parse(savedConfig)
  }
  return {
    siliconFlow: {
      apiKey: '',
      baseUrl: 'https://api.siliconflow.cn/v1',
      accessToken: ''
    }
  }
}

// 调用硅基流动模型
const callSiliconFlowModel = async (modelKey, prompt, context = []) => {
  try {
    const modelConfig = models[modelKey]
    if (!modelConfig) {
      throw new Error(`未知的模型: ${modelKey}`)
    }

    // 获取API配置
    const apiConfig = getApiConfig()
    const { apiKey, baseUrl } = apiConfig.siliconFlow

    if (!apiKey) {
      throw new Error('API密钥未配置，请在设置中配置API密钥')
    }

    // 创建客户端
    const siliconFlowClient = createSiliconFlowClient(apiKey, baseUrl)

    // 构建消息格式
    const messages = [
      {
        role: 'system',
        content: '你是一个智能助手，参与多模型协作讨论。请基于问题和上下文提供详细、专业的回答。'
      },
      {
        role: 'user',
        content: prompt
      }
    ]

    // 添加上下文消息
    context.forEach(msg => {
      if (msg.modelKey === 'user') {
        messages.push({
          role: 'user',
          content: msg.content
        })
      } else {
        messages.push({
          role: 'assistant',
          content: msg.content
        })
      }
    })

    const startTime = Date.now()
    const response = await siliconFlowClient.post('/chat/completions', {
      model: modelConfig.name,
      messages: messages,
      temperature: 0.7,
      max_tokens: 1000
    })
    const endTime = Date.now()

    return {
      model: modelConfig.displayName,
      content: response.data.choices[0].message.content,
      timestamp: new Date().toISOString(),
      modelKey,
      responseTime: endTime - startTime,
      usage: response.data.usage
    }
  } catch (error) {
    console.error(`调用硅基流动模型 ${modelKey} 失败:`, error)
    throw error
  }
}

// 测试API连接
const testAPIConnection = async () => {
  try {
    // 获取API配置
    const apiConfig = getApiConfig()
    const { apiKey, baseUrl } = apiConfig.siliconFlow

    if (!apiKey) {
      return {
        success: false,
        error: 'API密钥未配置，请在设置中配置API密钥'
      }
    }

    // 创建客户端
    const siliconFlowClient = createSiliconFlowClient(apiKey, baseUrl)

    const response = await siliconFlowClient.get('/models')
    return {
      success: true,
      models: response.data.data
    }
  } catch (error) {
    console.error('API连接测试失败:', error)
    return {
      success: false,
      error: error.message
    }
  }
}

export {
  callSiliconFlowModel,
  testAPIConnection
}