// components/layout.js

import Header from './header'
import Footer from './footer'
import 'react-notifications/lib/notifications.css';
import { NotificationContainer } from 'react-notifications';

export default function Layout({ children, searchText, changeSearch, fitsWindow }) {
  return (
    <div className={'flex flex-col min-h-screen' + (fitsWindow ? ' lg:h-screen lg:min-h-[720px]' : '')}>
      <Header searchText={searchText} changeSearch={changeSearch} />
      <main className={'grow' + (fitsWindow ? ' lg:min-h-0' : '')}>{children}</main>
      <Footer />
      <NotificationContainer/>
    </div>
  )
}