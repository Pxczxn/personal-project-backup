// AI模型集成模块

// 模拟AI模型响应
const mockResponses = {
  glm: {
    name: 'GLM',
    color: '#ff6b6b',
    responses: [
      '我认为这个问题的核心在于理解用户的真实需求。',
      '从技术角度来看，我们需要考虑多个因素。',
      '基于我的分析，最佳解决方案是采用模块化设计。',
      '我同意之前的观点，但还需要补充一些细节。',
      '经过深思熟虑，我认为我们已经达成了一致的结论。'
    ]
  },
  claude: {
    name: 'Claude',
    color: '#4ecdc4',
    responses: [
      '让我从不同的角度分析这个问题。',
      '考虑到各种因素，我认为我们需要采取综合策略。',
      '我赞同前面的分析，同时也有一些补充意见。',
      '通过对比不同方案，我认为最佳选择是明确的。',
      '经过充分讨论，我认为我们已经形成了统一的意见。'
    ]
  },
  deepseek: {
    name: 'Deepseek',
    color: '#45b7d1',
    responses: [
      '基于我的知识储备，我来分析这个问题。',
      '从数据驱动的角度来看，我们需要考虑以下因素。',
      '我支持之前的观点，同时提出一些改进建议。',
      '通过系统分析，我认为我们已经找到了解决方案。',
      '综合各方意见，我认为我们已经达成了共识。'
    ]
  },
  gpt: {
    name: 'GPT',
    color: '#96ceb4',
    responses: [
      '让我分析一下这个问题的各个方面。',
      '考虑到各种可能性，我认为最佳方案是平衡各方面因素。',
      '我同意前面的分析，并想进一步阐述我的观点。',
      '通过全面考虑，我认为我们已经找到了最佳解决方案。',
      '经过充分讨论，我认为我们已经达成了一致的结论。'
    ]
  }
}

// 模拟AI模型调用
const callAI = async (model, prompt, context) => {
  // 模拟网络延迟
  await new Promise(resolve => setTimeout(resolve, Math.random() * 1000 + 500))
  
  const modelData = mockResponses[model]
  if (!modelData) {
    throw new Error(`未知的模型: ${model}`)
  }
  
  // 随机选择一个响应
  const randomIndex = Math.floor(Math.random() * modelData.responses.length)
  const response = modelData.responses[randomIndex]
  
  return {
    model: modelData.name,
    content: response,
    timestamp: new Date().toISOString(),
    modelKey: model
  }
}

// 获取所有可用模型
const getAvailableModels = () => {
  return Object.keys(mockResponses).map(key => ({
    key,
    name: mockResponses[key].name,
    color: mockResponses[key].color
  }))
}

export {
  callAI,
  getAvailableModels,
  mockResponses
}