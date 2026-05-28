import React, { useState, useEffect } from 'react'
import './App.css'
import { callAI, getAvailableModels } from './models/aiModels'
import { callSiliconFlowModel, testAPIConnection } from './models/siliconFlowAPI'
import { checkConsistency, generateConclusion } from './utils/consistencyCheck'
import { runTests } from './utils/testModule'

function App() {
  const [userInput, setUserInput] = useState('')
  const [discussionStarted, setDiscussionStarted] = useState(false)
  const [discussionMessages, setDiscussionMessages] = useState([])
  const [currentRound, setCurrentRound] = useState(0)
  const [maxRounds, setMaxRounds] = useState(5)
  const [availableModels, setAvailableModels] = useState([])
  const [selectedModels, setSelectedModels] = useState(['glm', 'claude', 'deepseek', 'gpt'])
  const [isDiscussionActive, setIsDiscussionActive] = useState(false)
  const [isConsistent, setIsConsistent] = useState(false)
  const [consistencyScore, setConsistencyScore] = useState(0)
  const [conclusion, setConclusion] = useState('')
  const [discussionCompleted, setDiscussionCompleted] = useState(false)
  const [isTesting, setIsTesting] = useState(false)
  const [testResults, setTestResults] = useState(null)
  const [apiConnected, setApiConnected] = useState(null)
  const [useSiliconFlow, setUseSiliconFlow] = useState(false)

  useEffect(() => {
    // 加载可用模型
    setAvailableModels(getAvailableModels())
  }, [])

  const handleSubmit = (e) => {
    e.preventDefault()
    if (userInput.trim()) {
      startDiscussion()
    }
  }

  const startDiscussion = () => {
    setDiscussionStarted(true)
    setDiscussionMessages([{
      model: '用户',
      content: userInput,
      timestamp: new Date().toISOString(),
      modelKey: 'user'
    }])
    setCurrentRound(0)
    setIsDiscussionActive(true)
    runDiscussion()
  }

  const runDiscussion = async () => {
    if (currentRound >= maxRounds) {
      setIsDiscussionActive(false)
      setDiscussionCompleted(true)
      // 生成最终结论
      const finalConclusion = generateConclusion(discussionMessages)
      setConclusion(finalConclusion)
      return
    }

    for (const model of selectedModels) {
      try {
        let response
        if (useSiliconFlow) {
          response = await callSiliconFlowModel(model, userInput, discussionMessages)
        } else {
          response = await callAI(model, userInput, discussionMessages)
        }
        setDiscussionMessages(prev => [...prev, response])
        // 模拟不同模型的思考时间
        await new Promise(resolve => setTimeout(resolve, 1000))
      } catch (error) {
        console.error(`调用模型 ${model} 失败:`, error)
      }
    }

    // 检查一致性
    const consistencyResult = checkConsistency(discussionMessages, selectedModels)
    setConsistencyScore(consistencyResult.similarity)
    
    if (consistencyResult.consistent) {
      setIsConsistent(true)
      setIsDiscussionActive(false)
      setDiscussionCompleted(true)
      // 生成综合结论
      const finalConclusion = generateConclusion(discussionMessages)
      setConclusion(finalConclusion)
      return
    }

    setCurrentRound(prev => prev + 1)
    runDiscussion()
  }

  // 测试API连接
  const testConnection = async () => {
    setApiConnected(null)
    const result = await testAPIConnection()
    setApiConnected(result)
  }

  // 运行完整测试
  const runFullTest = async () => {
    setIsTesting(true)
    setTestResults(null)
    const results = await runTests()
    setTestResults(results)
    setIsTesting(false)
  }

  // 切换使用硅基流动模型
  const toggleSiliconFlow = () => {
    setUseSiliconFlow(!useSiliconFlow)
  }

  // 设置相关状态
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [apiConfig, setApiConfig] = useState({
    siliconFlow: {
      apiKey: '',
      baseUrl: 'https://api.siliconflow.cn/v1',
      accessToken: ''
    }
  })
  const [configSaved, setConfigSaved] = useState(false)
  const [configError, setConfigError] = useState('')

  // 加载本地存储的配置
  useEffect(() => {
    const savedConfig = localStorage.getItem('apiConfig')
    if (savedConfig) {
      setApiConfig(JSON.parse(savedConfig))
    }
  }, [])

  // 打开设置面板
  const openSettings = () => {
    setSettingsOpen(true)
    setConfigSaved(false)
    setConfigError('')
  }

  // 关闭设置面板
  const closeSettings = () => {
    setSettingsOpen(false)
  }

  // 保存配置
  const saveConfig = () => {
    try {
      // 验证API密钥
      if (!apiConfig.siliconFlow.apiKey.trim()) {
        throw new Error('API密钥不能为空')
      }
      
      // 验证基础URL
      if (!apiConfig.siliconFlow.baseUrl.trim()) {
        throw new Error('基础URL不能为空')
      }
      
      // 保存到本地存储
      localStorage.setItem('apiConfig', JSON.stringify(apiConfig))
      
      // 显示保存成功消息
      setConfigSaved(true)
      setConfigError('')
      
      // 3秒后自动关闭设置面板
      setTimeout(() => {
        setSettingsOpen(false)
      }, 3000)
    } catch (error) {
      setConfigError(error.message)
      setConfigSaved(false)
    }
  }

  // 重置配置到默认值
  const resetConfig = () => {
    setApiConfig({
      siliconFlow: {
        apiKey: '',
        baseUrl: 'https://api.siliconflow.cn/v1',
        accessToken: ''
      }
    })
    setConfigError('')
  }

  return (
    <div className="app">
      <div className="app-header">
        <h1>AI多模型协作讨论工具</h1>
        <p>基于多个AI模型的协作讨论，提供全面可靠的答案</p>
        <button className="settings-button" onClick={openSettings}>
          设置
        </button>
      </div>

      <div className="user-input-section">
        <h2>输入讨论主题或问题</h2>
        <form onSubmit={handleSubmit}>
          <textarea
            value={userInput}
            onChange={(e) => setUserInput(e.target.value)}
            placeholder="请输入您的问题或讨论主题..."
            rows={6}
          />
          <button type="submit" disabled={discussionStarted}>
            {discussionStarted ? '讨论进行中' : '开始讨论'}
          </button>
        </form>
      </div>

      {/* 讨论区域 */}
      <div className="discussion-section">
        <h2>讨论过程</h2>
        <div className="discussion-content">
          {!discussionStarted ? (
            <p>请输入问题并点击开始讨论按钮</p>
          ) : (
            discussionMessages.map((message, index) => (
              <div key={index} className={`discussion-message model-${message.modelKey}`}>
                <div className="message-header">
                  <span className="model-name">{message.model}</span>
                  <span className="message-time">
                    {new Date(message.timestamp).toLocaleString()}
                  </span>
                </div>
                <div className="message-content">
                  {message.content}
                </div>
              </div>
            ))
          )}
          {isDiscussionActive && (
            <div className="discussion-message">
              <div className="message-header">
                <span className="model-name">系统</span>
                <span className="message-time">{new Date().toLocaleString()}</span>
              </div>
              <div className="message-content">
                讨论进行中，第 {currentRound + 1} 轮...
              </div>
            </div>
          )}
        </div>
      </div>

      {/* 结果区域 */}
      <div className="result-section">
        <h2>讨论结果</h2>
        <div className="result-content">
          {!discussionStarted ? (
            <p>讨论结果将在这里显示</p>
          ) : !discussionCompleted ? (
            <div>
              <p>讨论进行中，正在检测一致性...</p>
              <p>当前一致性得分: {Math.round(consistencyScore * 100)}%</p>
            </div>
          ) : (
            <div>
              <div className="consistency-status">
                <h3>一致性状态：{isConsistent ? '已达成一致' : '未达成一致'}</h3>
                <p>一致性得分：{Math.round(consistencyScore * 100)}%</p>
              </div>
              <div className="conclusion">
                <h3>综合结论</h3>
                <pre>{conclusion}</pre>
              </div>
              <div className="result-actions">
                <button onClick={() => {
                  // 导出结论
                  const element = document.createElement('a');
                  const textFile = new Blob([conclusion], {type: 'text/plain'});
                  element.href = URL.createObjectURL(textFile);
                  element.download = 'ai-discussion-conclusion.txt';
                  document.body.appendChild(element);
                  element.click();
                  document.body.removeChild(element);
                }}>
                  导出结论
                </button>
                <button onClick={() => {
                  // 保存讨论过程
                  const discussionData = JSON.stringify({
                    userInput,
                    messages: discussionMessages,
                    conclusion,
                    consistencyScore,
                    isConsistent,
                    timestamp: new Date().toISOString()
                  }, null, 2);
                  const element = document.createElement('a');
                  const textFile = new Blob([discussionData], {type: 'application/json'});
                  element.href = URL.createObjectURL(textFile);
                  element.download = 'ai-discussion-process.json';
                  document.body.appendChild(element);
                  element.click();
                  document.body.removeChild(element);
                }}>
                  保存讨论过程
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* 硅基流动API测试区域 */}
      <div className="settings-section">
        <h2>硅基流动API测试</h2>
        <div className="setting-group">
          <label>使用硅基流动模型</label>
          <div className="toggle-switch">
            <input 
              type="checkbox" 
              checked={useSiliconFlow} 
              onChange={toggleSiliconFlow} 
              id="siliconFlowToggle"
            />
            <label htmlFor="siliconFlowToggle"></label>
          </div>
        </div>
        <div className="setting-group">
          <button onClick={testConnection} disabled={isTesting}>
            测试API连接
          </button>
          {apiConnected && (
            <div className={`api-status ${apiConnected.success ? 'success' : 'error'}`}>
              {apiConnected.success ? 'API连接成功' : `API连接失败: ${apiConnected.error}`}
            </div>
          )}
        </div>
        <div className="setting-group">
          <button onClick={runFullTest} disabled={isTesting}>
            {isTesting ? '测试中...' : '运行完整测试'}
          </button>
        </div>
        {testResults && (
          <div className="test-results">
            <h3>测试结果</h3>
            <div className="test-summary">
              测试完成，共执行 {testResults.length} 个测试用例
            </div>
            {/* 这里可以添加详细的测试结果显示 */}
          </div>
        )}
      </div>

      {/* 设置区域 */}
      <div className="settings-section">
        <h2>系统设置</h2>
        <div className="setting-group">
          <label>参与讨论的AI模型</label>
          <div className="model-selection">
            {availableModels.map(model => (
              <label key={model.key} className="model-checkbox">
                <input
                  type="checkbox"
                  checked={selectedModels.includes(model.key)}
                  onChange={(e) => {
                    if (e.target.checked) {
                      setSelectedModels(prev => [...prev, model.key])
                    } else {
                      setSelectedModels(prev => prev.filter(m => m !== model.key))
                    }
                  }}
                />
                <span style={{ color: model.color }}>{model.name}</span>
              </label>
            ))}
          </div>
        </div>
        <div className="setting-group">
          <label>讨论轮次限制</label>
          <input 
            type="number" 
            value={maxRounds} 
            onChange={(e) => setMaxRounds(parseInt(e.target.value) || 1)} 
            min={1} 
            max={20} 
          />
        </div>
        <div className="setting-group">
          <label>讨论速度</label>
          <select>
            <option value="fast">快速</option>
            <option value="normal">正常</option>
            <option value="slow">慢速</option>
          </select>
        </div>
      </div>

      {/* 设置面板 */}
      {settingsOpen && (
        <div className="settings-modal">
          <div className="settings-panel">
            <div className="settings-header">
              <h2>API配置设置</h2>
              <button className="close-button" onClick={closeSettings}>
                ×
              </button>
            </div>
            
            <div className="settings-content">
              <div className="api-config-section">
                <h3>硅基流动API配置</h3>
                
                <div className="config-group">
                  <label>API密钥</label>
                  <input
                    type="password"
                    value={apiConfig.siliconFlow.apiKey}
                    onChange={(e) => setApiConfig({
                      ...apiConfig,
                      siliconFlow: {
                        ...apiConfig.siliconFlow,
                        apiKey: e.target.value
                      }
                    })}
                    placeholder="请输入API密钥"
                  />
                </div>
                
                <div className="config-group">
                  <label>基础URL</label>
                  <input
                    type="text"
                    value={apiConfig.siliconFlow.baseUrl}
                    onChange={(e) => setApiConfig({
                      ...apiConfig,
                      siliconFlow: {
                        ...apiConfig.siliconFlow,
                        baseUrl: e.target.value
                      }
                    })}
                    placeholder="API基础URL"
                  />
                </div>
                
                <div className="config-group">
                  <label>访问令牌（可选）</label>
                  <input
                    type="password"
                    value={apiConfig.siliconFlow.accessToken}
                    onChange={(e) => setApiConfig({
                      ...apiConfig,
                      siliconFlow: {
                        ...apiConfig.siliconFlow,
                        accessToken: e.target.value
                      }
                    })}
                    placeholder="请输入访问令牌（可选）"
                  />
                </div>
              </div>
              
              {/* 预留扩展接口 */}
              <div className="api-config-section">
                <h3>其他API配置</h3>
                <p>后续将支持更多第三方API服务的配置</p>
              </div>
            </div>
            
            <div className="settings-footer">
              {configError && (
                <div className="config-error">
                  {configError}
                </div>
              )}
              {configSaved && (
                <div className="config-success">
                  配置保存成功！
                </div>
              )}
              
              <div className="settings-buttons">
                <button className="reset-button" onClick={resetConfig}>
                  重置
                </button>
                <button className="save-button" onClick={saveConfig}>
                  保存配置
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default App