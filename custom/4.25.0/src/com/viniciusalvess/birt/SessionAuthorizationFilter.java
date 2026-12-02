package com.viniciusalvess.birt;

import jakarta.servlet.*;
import jakarta.servlet.http.*;
import javax.naming.InitialContext;
import javax.sql.DataSource;
import java.io.IOException;
import java.sql.*;
import java.time.Instant;
import java.util.regex.Pattern;

/** Validates Laravel database sessions and binds the verified principal to Tomcat's viewer session. */
public final class SessionAuthorizationFilter implements Filter {
    private static final String ATTR = SessionAuthorizationFilter.class.getName()+".principal";
    private static final Pattern ID = Pattern.compile("[0-9]{1,20}");
    private DataSource source;
    private long lifetimeSeconds;

    private record Principal(String sessionId, String userId, String tenantId, String userUuid, String tenantUuid, long checkedAt) {
        Principal checked() { return new Principal(sessionId,userId,tenantId,userUuid,tenantUuid,Instant.now().getEpochSecond()); }
    }

    @Override public void init(FilterConfig config) throws ServletException {
        try {
            lifetimeSeconds=Long.parseLong(System.getProperty("birt.session.lifetime.seconds","7200"));
            if(lifetimeSeconds<60 || lifetimeSeconds>604800) throw new IllegalArgumentException("session lifetime out of allowed range");
        } catch(Exception e) { throw new ServletException("Session authorization initialization failed",e); }
    }

    @Override public void doFilter(ServletRequest req, ServletResponse res, FilterChain chain) throws IOException, ServletException {
        HttpServletRequest request=(HttpServletRequest)req; HttpServletResponse response=(HttpServletResponse)res;
        if("/healthz.jsp".equals(request.getServletPath())) { chain.doFilter(request,response); return; }
        HttpSession http=request.getSession(false);
        Principal principal=http==null?null:(Principal)http.getAttribute(ATTR);
        for(String name:new String[]{"__sid","__userid","__tenantid","__user_uuid","__tenant_uuid"}) {
            String[] values=request.getParameterValues(name);
            if(values!=null && values.length!=1) { deny(response); return; }
        }
        String sid=request.getParameter("__sid");
        try {
            if(sid!=null && !sid.isBlank()) {
                principal=validate(sid,request.getParameter("__userid"),request.getParameter("__tenantid"),request.getParameter("__user_uuid"),request.getParameter("__tenant_uuid"));
                if(principal==null) { deny(response); return; }
                http=request.getSession(true); http.setAttribute(ATTR,principal);
            } else if(principal==null) { deny(response); return; }
            else {
                if(!sameIfPresent(request,"__userid",principal.userId()) || !sameIfPresent(request,"__tenantid",principal.tenantId()) || !sameIfPresent(request,"__user_uuid",principal.userUuid()) || !sameIfPresent(request,"__tenant_uuid",principal.tenantUuid())) { deny(response); return; }
                if(Instant.now().getEpochSecond()-principal.checkedAt()>10) {
                    Principal current=validate(principal.sessionId(),principal.userId(),principal.tenantId(),principal.userUuid(),principal.tenantUuid());
                    if(current==null) { http.invalidate(); deny(response); return; }
                    principal=current; http.setAttribute(ATTR,principal);
                }
            }
            chain.doFilter(request,response);
        } catch(Exception e) { deny(response); }
    }

    private Principal validate(String sid,String uid,String tid,String userUuid,String tenantUuid) throws SQLException, javax.naming.NamingException {
        if(sid==null || sid.isBlank() || sid.length()>255 || !numeric(uid) || !numeric(tid) || userUuid==null || tenantUuid==null || userUuid.length()>255 || tenantUuid.length()>255) return null;
        long cutoff=Instant.now().getEpochSecond()-lifetimeSeconds;
        String sql="SELECT u.id, t.id, u.uuid_hash, t.uuid_hash FROM sessions s JOIN users u ON u.id=s.user_id JOIN users t ON t.id=? LEFT JOIN users_tenants ut ON ut.user_id=u.id AND ut.user_tenant_id=t.id AND ut.deleted_at IS NULL WHERE s.id=? AND s.user_id=? AND s.last_activity>=? AND u.deleted_at IS NULL AND t.deleted_at IS NULL AND COALESCE(u.inactive,0)=0 AND COALESCE(t.inactive,0)=0 AND (u.user_tenant_id=t.id OR u.id=t.id OR ut.user_id IS NOT NULL) AND u.uuid_hash=? AND t.uuid_hash=?";
        DataSource ds=source;
        if(ds==null) {
            synchronized(this) {
                ds=source;
                if(ds==null) { ds=(DataSource)new InitialContext().lookup("java:comp/env/jdbc/birtdbcontext"); source=ds; }
            }
        }
        try(Connection c=ds.getConnection();PreparedStatement p=c.prepareStatement(sql)) {
            p.setLong(1,Long.parseLong(tid));p.setString(2,sid);p.setLong(3,Long.parseLong(uid));p.setLong(4,cutoff);p.setString(5,userUuid);p.setString(6,tenantUuid);
            try(ResultSet r=p.executeQuery()){if(!r.next())return null;return new Principal(sid,r.getString(1),r.getString(2),r.getString(3),r.getString(4),Instant.now().getEpochSecond());}
        }
    }
    private static boolean numeric(String s){return s!=null && ID.matcher(s).matches();}
    private static boolean sameIfPresent(HttpServletRequest r,String name,String expected){String v=r.getParameter(name);return v==null || v.equals(expected);}
    private static void deny(HttpServletResponse r)throws IOException{r.setStatus(401);r.setHeader("Cache-Control","no-store");r.setContentType("text/plain;charset=UTF-8");r.getWriter().write("Unauthorized");}
}
