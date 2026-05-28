// 一致性达成判定机制

// 简单的文本相似度计算（基于词频）
const calculateSimilarity = (text1, text2) => {
  const words1 = text1.toLowerCase().split(/\s+/).filter(word => word.length > 0)
  const words2 = text2.toLowerCase().split(/\s+/).filter(word => word.length > 0)
  
  const wordSet = new Set([...words1, ...words2])
  const vector1 = []
  const vector2 = []
  
  for (const word of wordSet) {
    vector1.push(words1.filter(w => w === word).length)
    vector2.push(words2.filter(w => w === word).length)
  }
  
  const dotProduct = vector1.reduce((sum, val, i) => sum + val * vector2[i], 0)
  const magnitude1 = Math.sqrt(vector1.reduce((sum, val) => sum + val * val, 0))
  const magnitude2 = Math.sqrt(vector2.reduce((sum, val) => sum + val * val, 0))
  
  if (magnitude1 === 0 || magnitude2 === 0) return 0
  return dotProduct / (magnitude1 * magnitude2)
}

// 检测AI模型观点的一致性
const checkConsistency = (messages, modelKeys) => {
  // 提取每个模型的最新发言
  const latestMessages = {}  
  
  for (let i = messages.length - 1; i >= 0; i--) {
    const message = messages[i]
    if (modelKeys.includes(message.modelKey)) {
      if (!latestMessages[message.modelKey]) {
        latestMessages[message.modelKey] = message.content
      }
    }
  }
  
  // 检查是否所有模型都有发言
  if (Object.keys(latestMessages).length !== modelKeys.length) {
    return { consistent: false, similarity: 0 }
  }
  
  // 计算所有模型之间的相似度
  const modelContents = Object.values(latestMessages)
  let totalSimilarity = 0
  let pairCount = 0
  
  for (let i = 0; i < modelContents.length; i++) {
    for (let j = i + 1; j < modelContents.length; j++) {
      totalSimilarity += calculateSimilarity(modelContents[i], modelContents[j])
      pairCount++
    }
  }
  
  const averageSimilarity = pairCount > 0 ? totalSimilarity / pairCount : 0
  const consistent = averageSimilarity >= 0.7 // 70%相似度视为一致
  
  return {
    consistent,
    similarity: averageSimilarity,
    latestMessages
  }
}

// 生成综合结论
const generateConclusion = (messages) => {
  // 提取所有AI模型的发言
  const aiMessages = messages.filter(message => 
    ['glm', 'claude', 'deepseek', 'gpt'].includes(message.modelKey)
  )
  
  if (aiMessages.length === 0) {
    return '暂无AI讨论内容'
  }
  
  // 简单的结论生成逻辑
  let conclusion = '基于各AI模型的讨论，综合结论如下：\n\n'
  
  // 统计每个模型的主要观点
  const modelViews = {}
  aiMessages.forEach(message => {
    if (!modelViews[message.model]) {
      modelViews[message.model] = []
    }
    modelViews[message.model].push(message.content)
  })
  
  // 汇总每个模型的观点
  Object.entries(modelViews).forEach(([model, views]) => {
    conclusion += `【${model}的观点】\n`
    views.forEach((view, index) => {
      conclusion += `${index + 1}. ${view}\n`
    })
    conclusion += '\n'
  })
  
  conclusion += '【综合结论】\n'
  conclusion += '经过多模型协作讨论，我们认为...'
  
  return conclusion
}

export {
  checkConsistency,
  generateConclusion
}