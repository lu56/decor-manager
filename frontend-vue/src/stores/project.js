import { defineStore } from 'pinia'
import { ref, watch } from 'vue'

const STORAGE_KEY = 'decor_current_project_id'

export const useProjectStore = defineStore('project', () => {
  // 当前项目信息（跨页面共享，localStorage 持久化）
  const currentProject = ref(null)
  const currentProjectId = ref(localStorage.getItem(STORAGE_KEY) || null)

  function setCurrentProject(project) {
    currentProject.value = project
    currentProjectId.value = project?.id || null
  }

  function setCurrentProjectId(id) {
    currentProjectId.value = id || null
  }

  function clearCurrentProject() {
    currentProject.value = null
    currentProjectId.value = null
  }

  // 持久化到 localStorage
  watch(currentProjectId, (val) => {
    if (val) {
      localStorage.setItem(STORAGE_KEY, val)
    } else {
      localStorage.removeItem(STORAGE_KEY)
    }
  })

  return { currentProject, currentProjectId, setCurrentProject, setCurrentProjectId, clearCurrentProject }
})
