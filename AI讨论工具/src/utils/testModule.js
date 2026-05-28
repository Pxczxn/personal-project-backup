// 测试模块
import { callSiliconFlowModel, testAPIConnection } from '../models/siliconFlowAPI'

// 测试用例
const testCases = [
  {
    id: 1,
    name: '基本功能测试',
    prompt: '什么是人工智能？'
  },
  {
    id: 2,
    name: '技术深度测试',
    prompt: '请详细解释深度学习的工作原理'
  },
  {
    id: 3,
    name: '多轮对话测试',
    prompt: '如何提高编程能力？'
  }
]

// 执行测试
const runTests = async () => {
  console.log('开始测试硅基流动API...')
  
  // 测试API连接
  console.log('\n1. 测试API连接...')
  const connectionTest = await testAPIConnection()
  console.log('API连接测试结果:', connectionTest)
  
  if (!connectionTest.success) {
    console.log('API连接失败，测试终止')
    return
  }
  
  // 测试各个模型
  const models = ['glm', 'claude', 'deepseek', 'gpt']
  const testResults = []
  
  for (const model of models) {
    console.log(`\n2. 测试模型: ${model}`)
    
    for (const testCase of testCases) {
      console.log(`  测试用例: ${testCase.name}`)
      
      try {
        const startTime = Date.now()
        const result = await callSiliconFlowModel(model, testCase.prompt)
        const endTime = Date.now()
        
        testResults.push({
          model,
          testCase: testCase.name,
          success: true,
          response: result.content,
          responseTime: result.responseTime,
          usage: result.usage
        })
        
        console.log(`    ✓ 成功，响应时间: ${result.responseTime}ms`)
      } catch (error) {
        testResults.push({
          model,
          testCase: testCase.name,
          success: false,
          error: error.message
        })
        
        console.log(`    ✗ 失败: ${error.message}`)
      }
    }
  }
  
  // 生成测试报告
  generateTestReport(testResults)
  
  return testResults
}

// 生成测试报告
const generateTestReport = (testResults) => {
  console.log('\n=== 测试报告 ===')
  
  // 按模型分组
  const resultsByModel = {}
  testResults.forEach(result => {
    if (!resultsByModel[result.model]) {
      resultsByModel[result.model] = []
    }
    resultsByModel[result.model].push(result)
  })
  
  // 分析每个模型的性能
  Object.entries(resultsByModel).forEach(([model, results]) => {
    console.log(`\n模型: ${model}`)
    
    const successCount = results.filter(r => r.success).length
    const totalCount = results.length
    const successRate = (successCount / totalCount * 100).toFixed(2)
    
    console.log(`  成功率: ${successRate}% (${successCount}/${totalCount})`)
    
    // 计算平均响应时间
    const responseTimes = results.filter(r => r.success).map(r => r.responseTime)
    if (responseTimes.length > 0) {
      const avgResponseTime = responseTimes.reduce((sum, time) => sum + time, 0) / responseTimes.length
      console.log(`  平均响应时间: ${avgResponseTime.toFixed(2)}ms`)
    }
    
    // 计算平均token使用
    const usages = results.filter(r => r.success && r.usage).map(r => r.usage.total_tokens)
    if (usages.length > 0) {
      const avgTokens = usages.reduce((sum, tokens) => sum + tokens, 0) / usages.length
      console.log(`  平均Token使用: ${avgTokens.toFixed(2)}`)
    }
  })
  
  console.log('\n=== 测试完成 ===')
}

export {
  runTests,
  testCases
}