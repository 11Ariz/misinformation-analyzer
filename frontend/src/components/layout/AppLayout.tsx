import { Outlet } from 'react-router-dom'
import Sidebar from './Sidebar'
import TopBar from './TopBar'
import { Aurora } from '../reactbits'

export default function AppLayout() {
  return (
    <div className="relative flex h-screen overflow-hidden bg-[#06060C]">
      <Aurora intensity="subtle" />
      <Sidebar />
      <div className="relative z-10 flex-1 flex flex-col overflow-hidden">
        <TopBar />
        <main className="flex-1 overflow-y-auto p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
