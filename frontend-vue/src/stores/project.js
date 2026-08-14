import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useProjectStore = defineStore('project', () => {
  // 当前项目信息（跨页面共享）
  const currentProject = ref(null)
  const currentProjectId = ref(null)

  function setCurrentProject(project) {
    currentProject.value = project
    currentProjectId.value = project?.id || null
  }

  function clearCurrentProject() {
    currentProject.value = null
    currentProjectId.value = null
  }

  return { currentProject, currentProjectId, setCurrentProject, clearCurrentProject }
})
