const API = 'http://127.0.0.1:5000/api'

async function listTasks(q){
  const params = new URLSearchParams()
  if(q) params.set('q', q)
  const res = await fetch(`${API}/tasks?${params.toString()}`)
  const tasks = await res.json()
  const ul = document.getElementById('tasks')
  ul.innerHTML = ''
  tasks.forEach(t => {
    const li = document.createElement('li')
    li.textContent = `${t.title} ${t.done ? '(✓)' : ''} ${t.due_date ? 'due:'+t.due_date.split('T')[0] : ''}`
    const btn = document.createElement('button')
    btn.textContent = t.done ? 'Unmark' : 'Done'
    btn.onclick = async ()=>{
      await fetch(`${API}/tasks/${t.id}`, {method:'PATCH', headers:{'content-type':'application/json'}, body: JSON.stringify({done: !t.done})})
      listTasks(document.getElementById('q').value)
    }
    const del = document.createElement('button')
    del.textContent = 'Delete'
    del.onclick = async ()=>{
      await fetch(`${API}/tasks/${t.id}`, {method:'DELETE'})
      listTasks(document.getElementById('q').value)
    }
    li.appendChild(btn)
    li.appendChild(del)
    ul.appendChild(li)
  })
}

window.addEventListener('load', ()=>{
  document.getElementById('addForm').addEventListener('submit', async (e)=>{
    e.preventDefault()
    const title = document.getElementById('title').value
    const due = document.getElementById('due').value
    const priority = document.getElementById('priority').value
    const tags = document.getElementById('tags').value
    const body = {title}
    if(due) body.due_date = new Date(due).toISOString()
    if(priority) body.priority = Number(priority)
    if(tags) body.tags = tags
    await fetch(`${API}/tasks`, {method:'POST', headers:{'content-type':'application/json'}, body: JSON.stringify(body)})
    document.getElementById('addForm').reset()
    listTasks()
  })
  document.getElementById('searchBtn').addEventListener('click', ()=>listTasks(document.getElementById('q').value))
  document.getElementById('reloadBtn').addEventListener('click', ()=>listTasks())
  listTasks()
})
