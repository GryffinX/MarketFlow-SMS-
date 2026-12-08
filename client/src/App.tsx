import { useEffect, useState } from 'react'
import { useAuthStore, useUserStore } from './lib/store'
import { NavLink, BrowserRouter, Navigate, Routes, Route, useLocation } from 'react-router'
import { SERVER_HOST, PROD, showMessage } from './lib/utils'

import Stock from './pages/stock/page'
// import Portfolio from './pages/portfolio/page'
import HomePage from './pages/auth/page'
import TransactionPage from './pages/transactions/page'
import Leaderboard from './pages/leaderboard/page'
import AdminPage from './pages/admin/page'

const ProtectedRoute = ({ elem }: { elem: React.ReactNode }) => {
	const logged = useAuthStore(state => state.logged)

	return logged ? elem : <Navigate to="/" replace />
}


const App = () => {
	const logged = useAuthStore(state => state.logged)
	const login = useAuthStore(state => state.setLogged)
	const profile = useUserStore(state => state.update)
	const [checking, setChecking] = useState(() => Boolean(localStorage.getItem('token')) && window.location.pathname !== '/admin')
	const [authError, setAuthError] = useState(false)

	useEffect(() => {
		let active = true
		const token = localStorage.getItem('token')
		if (token && window.location.pathname !== '/admin') {
			fetch(`${PROD ? 'https' : 'http'}://${SERVER_HOST}/user/`, {
				headers: { Authorization: token },
			}).then(async res => {
				if (!active || localStorage.getItem('token') !== token) return
				if (res.status === 401) {
					localStorage.removeItem('token')
					login(false)
					profile(0, {})
				} else if (!res.ok) {
					throw new Error(`Session validation failed (${res.status})`)
				} else {
					const data = await res.json()
					if (!active || localStorage.getItem('token') !== token) return
					profile(data.balance, data.owned)
					login(true)
				}
				setChecking(false)
			}).catch(err => {
				console.error('Session validation failed', err)
				if (active) {
					setAuthError(true)
					setChecking(false)
				}
			})
		}

		const resetAfterLogout = () => {
			login(false)
			profile(0, {})
			setChecking(false)
			setAuthError(false)
			if (window.location.pathname === '/stocks' || window.location.pathname === '/transactions') {
				window.location.replace('/')
			}
		}
		const handleStorage = (event: StorageEvent) => {
			if (event.key !== 'token' && event.key !== null) return
			if (!localStorage.getItem('token')) resetAfterLogout()
			else window.location.reload()
		}
		const handlePageShow = (event: PageTransitionEvent) => {
			if (!event.persisted) return
			if (!localStorage.getItem('token')) resetAfterLogout()
			else window.location.reload()
		}
		window.addEventListener('storage', handleStorage)
		window.addEventListener('pageshow', handlePageShow)

		const socket = new WebSocket(`${PROD ? 'wss' : 'ws'}://${SERVER_HOST}/news/`)
		socket.onmessage = (ev: MessageEvent) => showMessage(JSON.parse(ev.data).message)
		socket.onclose = () => { if (socket.readyState === WebSocket.CLOSED) alert("Connection interrupted! Please refresh!") }

		return () => {
			active = false
			window.removeEventListener('storage', handleStorage)
			window.removeEventListener('pageshow', handlePageShow)
			if (socket.readyState === WebSocket.OPEN) socket.close()
		}
	}, [login, profile])

	return (
		<>
			<div id="toast" className="text-white py-3 px-5 fixed transition right-[25px] w-[300px] rounded z-[99999]"></div>

			<BrowserRouter>
				<Navbar />

				{authError ? <div className="text-white mt-[6rem] px-10">Unable to verify your session. Please refresh and try again.</div> : checking ? <div className="text-white mt-[6rem] px-10">Checking your session...</div> : <Routes>
					<Route path="/stocks" element={<ProtectedRoute elem={<Stock />} />} />
					<Route path="/transactions" element={<ProtectedRoute elem={<TransactionPage />} />} />
					<Route path="/leaderboard" element={<Leaderboard />} />
					<Route path="/" element={logged ? <Navigate to="/stocks" replace /> : <HomePage />} />
					<Route path="/admin" element={<AdminPage />} />
				</Routes>}
			</BrowserRouter>
		</>
	)
}

const Navbar = () => {
	const logged = useAuthStore(state => state.logged)
	const setLogged = useAuthStore(state => state.setLogged)
	const profile = useUserStore(state => state.update)
	const loc = useLocation()
	const [loggingOut, setLoggingOut] = useState(false)

	const logout = async () => {
		setLoggingOut(true)
		try {
			const token = localStorage.getItem('token')
			if (token) {
				const response = await fetch(`${PROD ? 'https' : 'http'}://${SERVER_HOST}/user/logout`, {
					method: 'POST',
					headers: { Authorization: token },
				})
				if (!response.ok && response.status !== 401) {
					throw new Error(`Logout failed (${response.status})`)
				}
			}
			if (localStorage.getItem('token') === token) localStorage.removeItem('token')
			setLogged(false)
			profile(0, {})
			window.location.replace('/')
		} catch (err) {
			console.error('Logout failed', err)
			showMessage('Logout failed. Please try again.', true)
		} finally {
			setLoggingOut(false)
		}
	}

	return (
		<header className="h-14 border-b border-border flex items-center px-4 md:px-28 justify-between shrink-0 bg-background z-40 fixed top-0 left-0 right-0">
			<div className="flex items-center gap-8">
				<div className="font-semibold text-2xl flex items-center gap-2">
					<NavLink to={logged ? (loc.pathname === '/stocks' ? '#' : '/stocks') : '/'}>Marketflow</NavLink>
				</div>
			</div>

			<div className="flex items-center gap-4 text-sm">
				{!logged ? <></> : 
					<>	
						<NavLink
							to='/stocks'
							className={`pb-4 pt-4 border-b-2 font-medium transition-colors ${loc.pathname === '/stocks' ? 'border-primary text-foreground' : 'border-transparent hover:text-foreground'}`}
						>Trade</NavLink>
						<NavLink
							to='/transactions'
							className={`pb-4 pt-4 border-b-2 font-medium transition-colors ${loc.pathname === '/transactions' ? 'border-primary text-foreground' : 'border-transparent hover:text-foreground'}`}
						>Transactions</NavLink>
						<button onClick={logout} disabled={loggingOut} className="pb-4 pt-4 border-b-2 font-medium transition-colors border-transparent hover:text-foreground">
							{loggingOut ? 'Logging out...' : 'Logout'}
						</button>
					</>
				}
			</div>
		</header>
	)
}

export default App
