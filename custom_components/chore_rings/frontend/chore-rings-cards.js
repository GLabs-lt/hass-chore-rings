var vt=Object.defineProperty;var bt=Object.getOwnPropertyDescriptor;var c=(r,t,e,s)=>{for(var o=s>1?void 0:s?bt(t,e):t,i=r.length-1,n;i>=0;i--)(n=r[i])&&(o=(s?n(t,e,o):n(o))||o);return s&&o&&vt(t,e,o),o};var ie=globalThis,ne=ie.ShadowRoot&&(ie.ShadyCSS===void 0||ie.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,we=Symbol(),Ie=new WeakMap,X=class{constructor(t,e,s){if(this._$cssResult$=!0,s!==we)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o,e=this.t;if(ne&&t===void 0){let s=e!==void 0&&e.length===1;s&&(t=Ie.get(e)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),s&&Ie.set(e,t))}return t}toString(){return this.cssText}},qe=r=>new X(typeof r=="string"?r:r+"",void 0,we),y=(r,...t)=>{let e=r.length===1?r[0]:t.reduce((s,o,i)=>s+(n=>{if(n._$cssResult$===!0)return n.cssText;if(typeof n=="number")return n;throw Error("Value passed to 'css' function must be a 'css' function result: "+n+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(o)+r[i+1],r[0]);return new X(e,r,we)},Ve=(r,t)=>{if(ne)r.adoptedStyleSheets=t.map(e=>e instanceof CSSStyleSheet?e:e.styleSheet);else for(let e of t){let s=document.createElement("style"),o=ie.litNonce;o!==void 0&&s.setAttribute("nonce",o),s.textContent=e.cssText,r.appendChild(s)}},ke=ne?r=>r:r=>r instanceof CSSStyleSheet?(t=>{let e="";for(let s of t.cssRules)e+=s.cssText;return qe(e)})(r):r;var{is:$t,defineProperty:yt,getOwnPropertyDescriptor:xt,getOwnPropertyNames:wt,getOwnPropertySymbols:kt,getPrototypeOf:Et}=Object,ae=globalThis,Be=ae.trustedTypes,St=Be?Be.emptyScript:"",At=ae.reactiveElementPolyfillSupport,G=(r,t)=>r,W={toAttribute(r,t){switch(t){case Boolean:r=r?St:null;break;case Object:case Array:r=r==null?r:JSON.stringify(r)}return r},fromAttribute(r,t){let e=r;switch(t){case Boolean:e=r!==null;break;case Number:e=r===null?null:Number(r);break;case Object:case Array:try{e=JSON.parse(r)}catch{e=null}}return e}},le=(r,t)=>!$t(r,t),Fe={attribute:!0,type:String,converter:W,reflect:!1,useDefault:!1,hasChanged:le};Symbol.metadata??=Symbol("metadata"),ae.litPropertyMetadata??=new WeakMap;var M=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=Fe){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){let s=Symbol(),o=this.getPropertyDescriptor(t,s,e);o!==void 0&&yt(this.prototype,t,o)}}static getPropertyDescriptor(t,e,s){let{get:o,set:i}=xt(this.prototype,t)??{get(){return this[e]},set(n){this[e]=n}};return{get:o,set(n){let u=o?.call(this);i?.call(this,n),this.requestUpdate(t,u,s)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??Fe}static _$Ei(){if(this.hasOwnProperty(G("elementProperties")))return;let t=Et(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(G("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(G("properties"))){let e=this.properties,s=[...wt(e),...kt(e)];for(let o of s)this.createProperty(o,e[o])}let t=this[Symbol.metadata];if(t!==null){let e=litPropertyMetadata.get(t);if(e!==void 0)for(let[s,o]of e)this.elementProperties.set(s,o)}this._$Eh=new Map;for(let[e,s]of this.elementProperties){let o=this._$Eu(e,s);o!==void 0&&this._$Eh.set(o,e)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){let e=[];if(Array.isArray(t)){let s=new Set(t.flat(1/0).reverse());for(let o of s)e.unshift(ke(o))}else t!==void 0&&e.push(ke(t));return e}static _$Eu(t,e){let s=e.attribute;return s===!1?void 0:typeof s=="string"?s:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){let t=new Map,e=this.constructor.elementProperties;for(let s of e.keys())this.hasOwnProperty(s)&&(t.set(s,this[s]),delete this[s]);t.size>0&&(this._$Ep=t)}createRenderRoot(){let t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Ve(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,e,s){this._$AK(t,s)}_$ET(t,e){let s=this.constructor.elementProperties.get(t),o=this.constructor._$Eu(t,s);if(o!==void 0&&s.reflect===!0){let i=(s.converter?.toAttribute!==void 0?s.converter:W).toAttribute(e,s.type);this._$Em=t,i==null?this.removeAttribute(o):this.setAttribute(o,i),this._$Em=null}}_$AK(t,e){let s=this.constructor,o=s._$Eh.get(t);if(o!==void 0&&this._$Em!==o){let i=s.getPropertyOptions(o),n=typeof i.converter=="function"?{fromAttribute:i.converter}:i.converter?.fromAttribute!==void 0?i.converter:W;this._$Em=o;let u=n.fromAttribute(e,i.type);this[o]=u??this._$Ej?.get(o)??u,this._$Em=null}}requestUpdate(t,e,s,o=!1,i){if(t!==void 0){let n=this.constructor;if(o===!1&&(i=this[t]),s??=n.getPropertyOptions(t),!((s.hasChanged??le)(i,e)||s.useDefault&&s.reflect&&i===this._$Ej?.get(t)&&!this.hasAttribute(n._$Eu(t,s))))return;this.C(t,e,s)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,e,{useDefault:s,reflect:o,wrapped:i},n){s&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,n??e??this[t]),i!==!0||n!==void 0)||(this._$AL.has(t)||(this.hasUpdated||s||(e=void 0),this._$AL.set(t,e)),o===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(e){Promise.reject(e)}let t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[o,i]of this._$Ep)this[o]=i;this._$Ep=void 0}let s=this.constructor.elementProperties;if(s.size>0)for(let[o,i]of s){let{wrapped:n}=i,u=this[o];n!==!0||this._$AL.has(o)||u===void 0||this.C(o,void 0,i,u)}}let t=!1,e=this._$AL;try{t=this.shouldUpdate(e),t?(this.willUpdate(e),this._$EO?.forEach(s=>s.hostUpdate?.()),this.update(e)):this._$EM()}catch(s){throw t=!1,this._$EM(),s}t&&this._$AE(e)}willUpdate(t){}_$AE(t){this._$EO?.forEach(e=>e.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(e=>this._$ET(e,this[e])),this._$EM()}updated(t){}firstUpdated(t){}};M.elementStyles=[],M.shadowRootOptions={mode:"open"},M[G("elementProperties")]=new Map,M[G("finalized")]=new Map,At?.({ReactiveElement:M}),(ae.reactiveElementVersions??=[]).push("2.1.2");var Te=globalThis,Xe=r=>r,ce=Te.trustedTypes,Ge=ce?ce.createPolicy("lit-html",{createHTML:r=>r}):void 0,Ze="$lit$",P=`lit$${Math.random().toFixed(9).slice(2)}$`,Qe="?"+P,Ct=`<${Qe}>`,N=document,R=()=>N.createComment(""),K=r=>r===null||typeof r!="object"&&typeof r!="function",Pe=Array.isArray,Mt=r=>Pe(r)||typeof r?.[Symbol.iterator]=="function",Ee=`[ 	
\f\r]`,Y=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,We=/-->/g,Ye=/>/g,L=RegExp(`>|${Ee}(?:([^\\s"'>=/]+)(${Ee}*=${Ee}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Re=/'/g,Ke=/"/g,et=/^(?:script|style|textarea|title)$/i,De=r=>(t,...e)=>({_$litType$:r,strings:t,values:e}),a=De(1),Q=De(2),es=De(3),U=Symbol.for("lit-noChange"),d=Symbol.for("lit-nothing"),Je=new WeakMap,O=N.createTreeWalker(N,129);function tt(r,t){if(!Pe(r)||!r.hasOwnProperty("raw"))throw Error("invalid template strings array");return Ge!==void 0?Ge.createHTML(t):t}var zt=(r,t)=>{let e=r.length-1,s=[],o,i=t===2?"<svg>":t===3?"<math>":"",n=Y;for(let u=0;u<e;u++){let l=r[u],p,m,f=-1,C=0;for(;C<l.length&&(n.lastIndex=C,m=n.exec(l),m!==null);)C=n.lastIndex,n===Y?m[1]==="!--"?n=We:m[1]!==void 0?n=Ye:m[2]!==void 0?(et.test(m[2])&&(o=RegExp("</"+m[2],"g")),n=L):m[3]!==void 0&&(n=L):n===L?m[0]===">"?(n=o??Y,f=-1):m[1]===void 0?f=-2:(f=n.lastIndex-m[2].length,p=m[1],n=m[3]===void 0?L:m[3]==='"'?Ke:Re):n===Ke||n===Re?n=L:n===We||n===Ye?n=Y:(n=L,o=void 0);let T=n===L&&r[u+1].startsWith("/>")?" ":"";i+=n===Y?l+Ct:f>=0?(s.push(p),l.slice(0,f)+Ze+l.slice(f)+P+T):l+P+(f===-2?u:T)}return[tt(r,i+(r[e]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),s]},J=class r{constructor({strings:t,_$litType$:e},s){let o;this.parts=[];let i=0,n=0,u=t.length-1,l=this.parts,[p,m]=zt(t,e);if(this.el=r.createElement(p,s),O.currentNode=this.el.content,e===2||e===3){let f=this.el.content.firstChild;f.replaceWith(...f.childNodes)}for(;(o=O.nextNode())!==null&&l.length<u;){if(o.nodeType===1){if(o.hasAttributes())for(let f of o.getAttributeNames())if(f.endsWith(Ze)){let C=m[n++],T=o.getAttribute(f).split(P),re=/([.?@])?(.*)/.exec(C);l.push({type:1,index:i,name:re[2],strings:T,ctor:re[1]==="."?Ae:re[1]==="?"?Ce:re[1]==="@"?Me:q}),o.removeAttribute(f)}else f.startsWith(P)&&(l.push({type:6,index:i}),o.removeAttribute(f));if(et.test(o.tagName)){let f=o.textContent.split(P),C=f.length-1;if(C>0){o.textContent=ce?ce.emptyScript:"";for(let T=0;T<C;T++)o.append(f[T],R()),O.nextNode(),l.push({type:2,index:++i});o.append(f[C],R())}}}else if(o.nodeType===8)if(o.data===Qe)l.push({type:2,index:i});else{let f=-1;for(;(f=o.data.indexOf(P,f+1))!==-1;)l.push({type:7,index:i}),f+=P.length-1}i++}}static createElement(t,e){let s=N.createElement("template");return s.innerHTML=t,s}};function I(r,t,e=r,s){if(t===U)return t;let o=s!==void 0?e._$Co?.[s]:e._$Cl,i=K(t)?void 0:t._$litDirective$;return o?.constructor!==i&&(o?._$AO?.(!1),i===void 0?o=void 0:(o=new i(r),o._$AT(r,e,s)),s!==void 0?(e._$Co??=[])[s]=o:e._$Cl=o),o!==void 0&&(t=I(r,o._$AS(r,t.values),o,s)),t}var Se=class{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){let{el:{content:e},parts:s}=this._$AD,o=(t?.creationScope??N).importNode(e,!0);O.currentNode=o;let i=O.nextNode(),n=0,u=0,l=s[0];for(;l!==void 0;){if(n===l.index){let p;l.type===2?p=new Z(i,i.nextSibling,this,t):l.type===1?p=new l.ctor(i,l.name,l.strings,this,t):l.type===6&&(p=new ze(i,this,t)),this._$AV.push(p),l=s[++u]}n!==l?.index&&(i=O.nextNode(),n++)}return O.currentNode=N,o}p(t){let e=0;for(let s of this._$AV)s!==void 0&&(s.strings!==void 0?(s._$AI(t,s,e),e+=s.strings.length-2):s._$AI(t[e])),e++}},Z=class r{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,e,s,o){this.type=2,this._$AH=d,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=s,this.options=o,this._$Cv=o?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode,e=this._$AM;return e!==void 0&&t?.nodeType===11&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=I(this,t,e),K(t)?t===d||t==null||t===""?(this._$AH!==d&&this._$AR(),this._$AH=d):t!==this._$AH&&t!==U&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):Mt(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==d&&K(this._$AH)?this._$AA.nextSibling.data=t:this.T(N.createTextNode(t)),this._$AH=t}$(t){let{values:e,_$litType$:s}=t,o=typeof s=="number"?this._$AC(t):(s.el===void 0&&(s.el=J.createElement(tt(s.h,s.h[0]),this.options)),s);if(this._$AH?._$AD===o)this._$AH.p(e);else{let i=new Se(o,this),n=i.u(this.options);i.p(e),this.T(n),this._$AH=i}}_$AC(t){let e=Je.get(t.strings);return e===void 0&&Je.set(t.strings,e=new J(t)),e}k(t){Pe(this._$AH)||(this._$AH=[],this._$AR());let e=this._$AH,s,o=0;for(let i of t)o===e.length?e.push(s=new r(this.O(R()),this.O(R()),this,this.options)):s=e[o],s._$AI(i),o++;o<e.length&&(this._$AR(s&&s._$AB.nextSibling,o),e.length=o)}_$AR(t=this._$AA.nextSibling,e){for(this._$AP?.(!1,!0,e);t!==this._$AB;){let s=Xe(t).nextSibling;Xe(t).remove(),t=s}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}},q=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,s,o,i){this.type=1,this._$AH=d,this._$AN=void 0,this.element=t,this.name=e,this._$AM=o,this.options=i,s.length>2||s[0]!==""||s[1]!==""?(this._$AH=Array(s.length-1).fill(new String),this.strings=s):this._$AH=d}_$AI(t,e=this,s,o){let i=this.strings,n=!1;if(i===void 0)t=I(this,t,e,0),n=!K(t)||t!==this._$AH&&t!==U,n&&(this._$AH=t);else{let u=t,l,p;for(t=i[0],l=0;l<i.length-1;l++)p=I(this,u[s+l],e,l),p===U&&(p=this._$AH[l]),n||=!K(p)||p!==this._$AH[l],p===d?t=d:t!==d&&(t+=(p??"")+i[l+1]),this._$AH[l]=p}n&&!o&&this.j(t)}j(t){t===d?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}},Ae=class extends q{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===d?void 0:t}},Ce=class extends q{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==d)}},Me=class extends q{constructor(t,e,s,o,i){super(t,e,s,o,i),this.type=5}_$AI(t,e=this){if((t=I(this,t,e,0)??d)===U)return;let s=this._$AH,o=t===d&&s!==d||t.capture!==s.capture||t.once!==s.once||t.passive!==s.passive,i=t!==d&&(s===d||o);o&&this.element.removeEventListener(this.name,this,s),i&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}},ze=class{constructor(t,e,s){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=s}get _$AU(){return this._$AM._$AU}_$AI(t){I(this,t)}};var Tt=Te.litHtmlPolyfillSupport;Tt?.(J,Z),(Te.litHtmlVersions??=[]).push("3.3.3");var st=(r,t,e)=>{let s=e?.renderBefore??t,o=s._$litPart$;if(o===void 0){let i=e?.renderBefore??null;s._$litPart$=o=new Z(t.insertBefore(R(),i),i,void 0,e??{})}return o._$AI(r),o};var He=globalThis,b=class extends M{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){let e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=st(e,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return U}};b._$litElement$=!0,b.finalized=!0,He.litElementHydrateSupport?.({LitElement:b});var Pt=He.litElementPolyfillSupport;Pt?.({LitElement:b});(He.litElementVersions??=[]).push("4.2.2");var $=r=>(t,e)=>{e!==void 0?e.addInitializer(()=>{customElements.define(r,t)}):customElements.define(r,t)};var Dt={attribute:!0,type:String,converter:W,reflect:!1,hasChanged:le},Ht=(r=Dt,t,e)=>{let{kind:s,metadata:o}=e,i=globalThis.litPropertyMetadata.get(o);if(i===void 0&&globalThis.litPropertyMetadata.set(o,i=new Map),s==="setter"&&((r=Object.create(r)).wrapped=!0),i.set(e.name,r),s==="accessor"){let{name:n}=e;return{set(u){let l=t.get.call(this);t.set.call(this,u),this.requestUpdate(n,l,r,!0,u)},init(u){return u!==void 0&&this.C(n,void 0,r,u),u}}}if(s==="setter"){let{name:n}=e;return function(u){let l=this[n];t.call(this,u),this.requestUpdate(n,l,r,!0,u)}}throw Error("Unsupported decorator location: "+s)};function h(r){return(t,e)=>typeof e=="object"?Ht(r,t,e):((s,o,i)=>{let n=o.hasOwnProperty(i);return o.constructor.createProperty(i,s),n?Object.getOwnPropertyDescriptor(o,i):void 0})(r,t,e)}function g(r){return h({...r,state:!0,attribute:!1})}var j=(r,t,e)=>(e.configurable=!0,e.enumerable=!0,Reflect.decorate&&typeof t!="object"&&Object.defineProperty(r,t,e),e);function V(r,t){return(e,s,o)=>{let i=n=>n.renderRoot?.querySelector(r)??null;if(t){let{get:n,set:u}=typeof s=="object"?e:o??(()=>{let l=Symbol();return{get(){return this[l]},set(p){this[l]=p}}})();return j(e,s,{get(){let l=n.call(this);return l===void 0&&(l=i(this),(l!==null||this.hasUpdated)&&u.call(this,l)),l}})}return j(e,s,{get(){return i(this)}})}}function Lt(r,t){r.dispatchEvent(new CustomEvent("hass-notification",{detail:{message:t},bubbles:!0,composed:!0}))}async function S(r,t,e,s){try{return await t.callService("chore_rings",e,s),!0}catch(o){return Lt(r,o?.message??String(o)),!1}}var ee=(r,t,e)=>S(r,t,"complete",{chore_id:e,source:"card"}),B=(r,t,e)=>S(r,t,"undo",{chore_id:e}),de=(r,t,e)=>S(r,t,"skip",{chore_id:e}),ue=(r,t,e,s)=>S(r,t,"snooze",{chore_id:e,until:s.toISOString()});var it=new Set(["on_track","due_soon","due","overdue"]),ot={overdue:0,due:1,due_soon:2,snoozed:3,on_track:4,scheduled:5,out_of_season:6,paused:7,done:8},rt={high:0,normal:1,low:2},w=r=>r?Date.parse(r):NaN;function he(r,t){if(r.status==="done")return 100;if(!it.has(r.status)&&r.status!=="snoozed")return r.progress;let e=w(r.cycle_start),s=w(r.next_due),o=s-e;if(!(o>0))return t>=s?200:0;let i=(t-e)/o*100;return Math.min(Math.max(i,0),200)}function x(r,t){return it.has(r.status)?t>=w(r.overdue_from)?"overdue":t>=w(r.next_due)?"due":r.due_soon_from&&t>=w(r.due_soon_from)?"due_soon":r.status==="overdue"||r.status==="due"?r.status:"on_track":r.status==="snoozed"&&r.snoozed_until&&t>=w(r.snoozed_until)?t>=w(r.overdue_from)?"overdue":"due":r.status}function pe(r,t,e){let s=r;if(t.chores?.length){let o=new Set(t.chores);s=s.filter(i=>o.has(i.chore_id))}if(t.area?.length){let o=new Set(t.area);s=s.filter(i=>i.area!==null&&o.has(i.area))}if(t.label?.length){let o=new Set(t.label);s=s.filter(i=>i.labels.some(n=>o.has(n)))}return s=s.filter(o=>{let i=x(o,e);return t.status?.length?t.status.includes(i):!(i==="scheduled"&&!t.show_scheduled||i==="done"||t.hide_on_track&&(i==="on_track"||i==="snoozed"))}),s=Ot(s,t.sort??"urgency",e),t.max_items&&t.max_items>0&&(s=s.slice(0,t.max_items)),s}function Ot(r,t,e){let s=[...r],o=(i,n)=>i.name.localeCompare(n.name);return t==="name"?s.sort(o):t==="next_due"?s.sort((i,n)=>w(i.next_due)-w(n.next_due)||o(i,n)):s.sort((i,n)=>ot[x(i,e)]-ot[x(n,e)]||rt[i.priority]-rt[n.priority]||w(i.next_due)-w(n.next_due)||o(i,n))}function nt(r,t){let e={overdue:[],today:[],week:[],later:[]},s=new Date(t);s.setHours(0,0,0,0);let o=new Date(s);o.setDate(s.getDate()+1);let i=new Date(s);i.setDate(s.getDate()+7);for(let n of r){let u=x(n,t),l=w(n.next_due);u==="overdue"?e.overdue.push(n):l<o.getTime()||u==="due"?e.today.push(n):l<i.getTime()?e.week.push(n):e.later.push(n)}return e}function at(r){let t=new Map;for(let e of r){let s=t.get(e.area)??[];s.push(e),t.set(e.area,s)}return t}function me(r,t){if(x(r,t)!=="overdue")return null;let s=(t-w(r.next_due))/36e5;return s<24?`+${Math.max(1,Math.floor(s))}h`:`+${Math.floor(s/24)}d`}var Nt=[["year",365*864e5],["month",30*864e5],["week",7*864e5],["day",864e5],["hour",36e5],["minute",6e4]];function A(r,t,e="en"){let s=w(r)-t,o=new Intl.RelativeTimeFormat(e,{numeric:"auto"});for(let[i,n]of Nt)if(Math.abs(s)>=n||i==="minute")return o.format(Math.round(s/n),i);return o.format(0,"minute")}function fe(r){let t=new Date(r);t.setHours(20,0,0,0),t.getTime()<=r+30*6e4&&t.setDate(t.getDate()+1);let e=new Date(r);return e.setDate(e.getDate()+1),e.setHours(9,0,0,0),[{key:"hour",until:new Date(r+36e5)},{key:"tonight",until:t},{key:"tomorrow",until:e},{key:"three_days",until:new Date(r+3*864e5)}]}function lt(r){let t=r.map(w).sort((s,o)=>s-o),e=[];for(let s=1;s<t.length;s++)e.push((t[s]-t[s-1])/864e5);return e}function ct(r){if(r.type!=="interval"||!r.due_after||!r.due_unit)return null;let t={hour:1/24,day:1,week:7,month:30.44,year:365.24}[r.due_unit];return r.due_after*t}function Le(r){if(!r)return"";let t=new Date(r),e=s=>String(s).padStart(2,"0");return`${t.getFullYear()}-${e(t.getMonth()+1)}-${e(t.getDate())}T${e(t.getHours())}:${e(t.getMinutes())}`}function te(r){if(!r)return null;let t=new Date(r);return Number.isNaN(t.getTime())?null:t.toISOString()}function ge(r){return{name:r?.name??"",emoji:r?.emoji??"",type:r?.type??"interval",due_after:r?.due_after??1,due_unit:r?.due_unit??"week",repeats:r?.repeats??!0,repeat_from:r?.repeat_from??"last_completion",start:r?Le(r.start):"",end:r?Le(r.end):"",grace_hours:r?r.grace_period/3600:0,area_id:r?.area??"",notes:r?.notes??"",priority:r?.priority??"normal",effort:r?.effort?String(r.effort):""}}function dt(r){let t={name:r.name.trim(),emoji:r.emoji.trim()||null,type:r.type,area_id:r.area_id||null,notes:r.notes.trim()||null,priority:r.priority,effort:r.effort?Number(r.effort):null,grace_period:{hours:r.grace_hours||0}};r.type==="interval"?(t.due_after=r.due_after,t.due_unit=r.due_unit,t.repeats=r.repeats,t.repeat_from=r.repeat_from):t.end=te(r.end);let e=te(r.start);return e&&(t.start=e),t}function ut(r,t){let e=dt(r);if(!t){for(let o of Object.keys(e))e[o]===null&&delete e[o];return e}let s=dt(ge(t));for(let o of Object.keys(e))JSON.stringify(e[o])===JSON.stringify(s[o])&&delete e[o];return e}var Oe={status:{scheduled:"Scheduled",on_track:"On track",due_soon:"Due soon",due:"Due",overdue:"Overdue",snoozed:"Snoozed",paused:"Paused",out_of_season:"Out of season",done:"Done"},agenda:{overdue:"Overdue",today:"Today",week:"This week",later:"Later"},snooze:{hour:"1 hour",tonight:"Tonight",tomorrow:"Tomorrow",three_days:"3 days",custom:"Custom"},unit:{hour:"hours",day:"days",week:"weeks",month:"months",year:"years"},type:{interval:"Interval",end_date:"End date"},repeat_from:{last_completion:"Last completion",fixed_interval:"Fixed interval"},priority:{low:"Low",normal:"Normal",high:"High"},action:{complete:"Complete",undo:"Undo",snooze:"Snooze",skip:"Skip",details:"Details",edit:"Edit",delete:"Delete",confirm_delete:"Delete for good",pause:"Pause",resume:"Resume",save:"Save",create:"Add chore",cancel:"Cancel",close:"Close",more:"More options",less:"Fewer options"},field:{name:"Name",emoji:"Emoji",type:"Type",due_after:"Due after",unit:"Unit",repeats:"Repeats",repeat_from:"Repeating from",start:"Start",end:"End",grace_period:"Grace period (hours)",area:"Area",notes:"Notes",priority:"Priority",effort:"Effort (minutes)",snooze_until:"Snooze until"},info:{next_due:"Next due",last_done:"Last done",by:"by",never:"Never",streak:"Streak",history:"History",no_history:"No completions yet",days_between:"Days between completions",planned:"planned",no_area:"No area",no_chores:"Nothing to show",all_done:"All caught up",hold_to_complete:"Hold to complete",loading:"Loading chores\u2026",not_set_up:"Chore Rings is not set up",unknown_chore:"Chore not found",choose_chore:"Choose a chore in the card editor",completed:"Completed",vacation:"Vacation mode is on"},editor:{title:"Title",chore_id:"Chore",chores:"Only these chores",area:"Areas",label:"Labels",status:"Statuses",max_items:"Maximum items",sort:"Sort by",sort_urgency:"Urgency",sort_name:"Name",sort_next_due:"Next due",ring_size:"Ring size (px)",show_labels:"Show names",compact:"Compact",group_by_area:"Group by area",hide_on_track:"Needs attention only",show_scheduled:"Show scheduled chores",show_add:"Show add button",animations:"Animations",animations_full:"Full",animations_reduced:"Reduced",animations_off:"Off",hold_time:"Hold time (ms)",overdue_pulse:"Pulse when overdue"},card:{ring:"Chore Rings: ring",ring_description:"One chore as a big ring. Hold to complete, tap for details.",grid:"Chore Rings: grid",grid_description:"Rings for a filtered set of chores, grouped by area.",agenda:"Chore Rings: agenda",agenda_description:"Chores grouped by Overdue, Today, This week and Later."}},Ut={en:Oe};function k(r,t){let e=Ut[(r??"en").split("-")[0]]??Oe,s=i=>t.split(".").reduce((n,u)=>n&&typeof n=="object"?n[u]:void 0,i),o=s(e)??s(Oe);return typeof o=="string"?o:t}var jt=["hour","day","week","month","year"],z=class extends b{constructor(){super(...arguments);this._draft=ge();this._more=!1}willUpdate(e){e.has("chore")&&(this._draft=ge(this.chore),this._more=!!this.chore)}get _lang(){return this.hass?.locale?.language??this.hass?.language??"en"}_set(e,s){this._draft={...this._draft,[e]:s}}_submit(e){e.preventDefault(),this._draft.name.trim()&&(this._draft.type==="end_date"&&!this._draft.end||this.dispatchEvent(new CustomEvent("form-submit",{detail:ut(this._draft,this.chore),bubbles:!0,composed:!0})))}render(){let e=i=>k(this._lang,i),s=this._draft,o=Object.values(this.hass?.areas??{}).sort((i,n)=>i.name.localeCompare(n.name));return a`<form @submit=${this._submit}>
      <div class="row">
        <label class="grow">
          ${e("field.name")}
          <input
            required
            .value=${s.name}
            @input=${i=>this._set("name",i.target.value)}
          />
        </label>
        <label class="narrow">
          ${e("field.emoji")}
          <input
            maxlength="8"
            .value=${s.emoji}
            @input=${i=>this._set("emoji",i.target.value)}
          />
        </label>
      </div>
      <label>
        ${e("field.type")}
        <select @change=${i=>this._set("type",i.target.value)}>
          ${["interval","end_date"].map(i=>a`<option value=${i} ?selected=${s.type===i}>${e(`type.${i}`)}</option>`)}
        </select>
      </label>
      ${s.type==="interval"?a`<div class="row">
            <label class="grow">
              ${e("field.due_after")}
              <input
                type="number"
                min="1"
                required
                .value=${String(s.due_after)}
                @input=${i=>this._set("due_after",Number(i.target.value))}
              />
            </label>
            <label class="grow">
              ${e("field.unit")}
              <select @change=${i=>this._set("due_unit",i.target.value)}>
                ${jt.map(i=>a`<option value=${i} ?selected=${s.due_unit===i}>${e(`unit.${i}`)}</option>`)}
              </select>
            </label>
          </div>`:a`<label>
            ${e("field.end")}
            <input
              type="datetime-local"
              required
              .value=${s.end}
              @input=${i=>this._set("end",i.target.value)}
            />
          </label>`}
      <label>
        ${e("field.area")}
        <select @change=${i=>this._set("area_id",i.target.value)}>
          <option value="" ?selected=${!s.area_id}>${e("info.no_area")}</option>
          ${o.map(i=>a`<option value=${i.area_id} ?selected=${s.area_id===i.area_id}>${i.name}</option>`)}
        </select>
      </label>
      <button type="button" class="link" @click=${()=>this._more=!this._more}>
        ${this._more?e("action.less"):e("action.more")}
      </button>
      ${this._more?this._renderMore(e):d}
      <div class="buttons">
        <button type="button" @click=${()=>this.dispatchEvent(new CustomEvent("form-cancel",{bubbles:!0,composed:!0}))}>
          ${e("action.cancel")}
        </button>
        <button type="submit" class="primary">${this.chore?e("action.save"):e("action.create")}</button>
      </div>
    </form>`}_renderMore(e){let s=this._draft;return a`
      <label>
        ${e("field.start")}
        <input
          type="datetime-local"
          .value=${s.start}
          @input=${o=>this._set("start",o.target.value)}
        />
      </label>
      ${s.type==="interval"?a`<label class="check">
              <input
                type="checkbox"
                .checked=${s.repeats}
                @change=${o=>this._set("repeats",o.target.checked)}
              />
              ${e("field.repeats")}
            </label>
            ${s.repeats?a`<label>
                  ${e("field.repeat_from")}
                  <select
                    @change=${o=>this._set("repeat_from",o.target.value)}
                  >
                    ${["last_completion","fixed_interval"].map(o=>a`<option value=${o} ?selected=${s.repeat_from===o}>${e(`repeat_from.${o}`)}</option>`)}
                  </select>
                </label>`:d}`:d}
      <div class="row">
        <label class="grow">
          ${e("field.grace_period")}
          <input
            type="number"
            min="0"
            step="any"
            .value=${String(s.grace_hours)}
            @input=${o=>this._set("grace_hours",Number(o.target.value))}
          />
        </label>
        <label class="grow">
          ${e("field.effort")}
          <input
            type="number"
            min="1"
            .value=${s.effort}
            @input=${o=>this._set("effort",o.target.value)}
          />
        </label>
      </div>
      <label>
        ${e("field.priority")}
        <select @change=${o=>this._set("priority",o.target.value)}>
          ${["low","normal","high"].map(o=>a`<option value=${o} ?selected=${s.priority===o}>${e(`priority.${o}`)}</option>`)}
        </select>
      </label>
      <label>
        ${e("field.notes")}
        <textarea
          rows="3"
          .value=${s.notes}
          @input=${o=>this._set("notes",o.target.value)}
        ></textarea>
      </label>
    `}};z.styles=y`
    form {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .row {
      display: flex;
      gap: 12px;
    }
    .grow {
      flex: 1;
    }
    .narrow {
      width: 5em;
    }
    label {
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 13px;
      color: var(--secondary-text-color);
    }
    label.check {
      flex-direction: row;
      align-items: center;
      gap: 8px;
      color: var(--primary-text-color);
    }
    input,
    select,
    textarea {
      font: inherit;
      font-size: 15px;
      padding: 8px;
      border-radius: 8px;
      border: 1px solid var(--divider-color, #ccc);
      background: var(--card-background-color, #fff);
      color: var(--primary-text-color);
    }
    input[type="checkbox"] {
      width: 18px;
      height: 18px;
    }
    .link {
      align-self: flex-start;
      border: none;
      background: none;
      padding: 0;
      color: var(--primary-color, #03a9f4);
      cursor: pointer;
      font: inherit;
    }
    .buttons {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
    }
    .buttons button {
      font: inherit;
      padding: 8px 16px;
      border-radius: 8px;
      border: none;
      cursor: pointer;
      background: var(--secondary-background-color, #eee);
      color: var(--primary-text-color);
    }
    .buttons .primary {
      background: var(--primary-color, #03a9f4);
      color: var(--text-primary-color, #fff);
    }
  `,c([h({attribute:!1})],z.prototype,"hass",2),c([h({attribute:!1})],z.prototype,"chore",2),c([g()],z.prototype,"_draft",2),c([g()],z.prototype,"_more",2),z=c([$("chore-rings-form")],z);var Ue=42,ht=2*Math.PI*Ue,mt=48.5,pt=2*Math.PI*mt,ft=34.5,Ne=2*Math.PI*ft,qt=300,Vt=10,Bt={on_track:"var(--chore-rings-on-track)",due_soon:"var(--chore-rings-due-soon)",due:"var(--chore-rings-due)",overdue:"var(--chore-rings-overdue)",snoozed:"var(--chore-rings-on-track)"};function gt(r){let t=r??"full";return t==="full"&&window.matchMedia?.("(prefers-reduced-motion: reduce)").matches?"reduced":t}var _=class extends b{constructor(){super(...arguments);this.progress=0;this.status="on_track";this.emoji=null;this.icon=null;this.badge=null;this.label="";this.size=96;this.animations="full";this.index=0;this.holdTime=500;this.pulse=!1;this.interactive=!0;this._drawn=!1;this._celebrating=!1;this._pressStart=0;this._pressX=0;this._pressY=0;this._completedByHold=!1;this._firstDraw=!0}celebrate(){this.animations!=="off"&&(window.clearTimeout(this._celebrateTimer),this._celebrating=!0,this._celebrateTimer=window.setTimeout(()=>this._celebrating=!1,750))}firstUpdated(){this.animations==="full"?requestAnimationFrame(()=>requestAnimationFrame(()=>{this._drawn=!0,window.setTimeout(()=>this._firstDraw=!1,650+this.index*40)})):(this._drawn=!0,this._firstDraw=!1)}disconnectedCallback(){super.disconnectedCallback(),window.clearTimeout(this._celebrateTimer),this._hold?.cancel()}willUpdate(e){e.has("animations")&&this.toggleAttribute("still",this.animations==="off")}get _shown(){return this._drawn?this._celebrating?100:this.progress:0}_transition(){if(this.animations==="off")return"none";let e="stroke 300ms ease, opacity 300ms ease";return this.animations==="reduced"?e:this._celebrating?`stroke-dashoffset 250ms ease-out, ${e}`:!this._drawn||this._firstDraw?`stroke-dashoffset 600ms ease-out ${this.index*40}ms, ${e}`:`stroke-dashoffset 500ms ease-in-out, ${e}`}_down(e){if(!this.interactive||e.button!==0)return;this._pressStart=performance.now(),this._pressX=e.clientX,this._pressY=e.clientY,this._completedByHold=!1,e.currentTarget.setPointerCapture?.(e.pointerId);let s=this._holdCircle;s&&(this._hold?.cancel(),this._hold=s.animate([{strokeDashoffset:`${Ne}`,opacity:1},{strokeDashoffset:"0",opacity:1}],{duration:this.holdTime,easing:"linear",fill:"forwards"}),this._hold.onfinish=()=>{this._completedByHold=!0,this._hold?.cancel(),this._hold=void 0,this.dispatchEvent(new CustomEvent("haptic",{detail:"success",bubbles:!0,composed:!0})),window.dispatchEvent(new CustomEvent("haptic",{detail:"success"})),this.celebrate(),this.dispatchEvent(new CustomEvent("ring-complete",{bubbles:!0,composed:!0}))})}_move(e){this._hold&&Math.hypot(e.clientX-this._pressX,e.clientY-this._pressY)>Vt&&this._cancel()}_up(){let e=!!this._hold,s=performance.now()-this._pressStart<qt;this._cancel(),e&&s&&!this._completedByHold&&this.dispatchEvent(new CustomEvent("ring-tap",{bubbles:!0,composed:!0}))}_cancel(){this._hold?.cancel(),this._hold=void 0}_key(e){(e.key==="Enter"||e.key===" ")&&(e.preventDefault(),this.dispatchEvent(new CustomEvent("ring-tap",{bubbles:!0,composed:!0})))}render(){let e=Math.min(Math.max(this._shown,0),200),s=ht*(1-Math.min(e,100)/100),o=pt*(1-Math.min(Math.max(e-100,0),100)/100),i=Bt[this.status]??"var(--chore-rings-idle)",n=this._transition(),u=this.status==="snoozed"||this.status==="paused"||this.status==="out_of_season",l=this.status==="scheduled"||this.status==="paused"||this.status==="out_of_season",p=this.pulse&&this.status==="overdue"&&this.animations==="full";return a`
      <div
        class="ring ${u?"dim":""} ${p?"pulse":""}"
        style="width:${this.size}px;height:${this.size}px"
        role="button"
        tabindex=${this.interactive?0:-1}
        aria-label=${this.label}
        @pointerdown=${this._down}
        @pointermove=${this._move}
        @pointerup=${this._up}
        @pointercancel=${this._cancel}
        @pointerleave=${this._cancel}
        @contextmenu=${m=>m.preventDefault()}
        @keydown=${this._key}
      >
        <svg viewBox="0 0 100 100" aria-hidden="true">
          <circle class="track ${l?"outline":""}" cx="50" cy="50" r=${Ue}></circle>
          ${l?d:Q`<circle
                class="arc"
                cx="50" cy="50" r=${Ue}
                stroke-dasharray=${ht}
                stroke-dashoffset=${s}
                style="stroke:${i};transition:${n}"
              ></circle>`}
          <circle
            class="overflow"
            cx="50" cy="50" r=${mt}
            stroke-dasharray=${pt}
            stroke-dashoffset=${o}
            style="transition:${n};opacity:${e>100?1:0}"
          ></circle>
          <circle class="hold" cx="50" cy="50" r=${ft} stroke-dasharray=${Ne} stroke-dashoffset=${Ne}></circle>
          <path
            class="check"
            d="M35 51 L46 62 L66 40"
            stroke-dasharray="48"
            stroke-dashoffset=${this._celebrating?0:48}
            style="opacity:${this._celebrating?1:0};transition:${this.animations==="off"?"none":"stroke-dashoffset 250ms ease-out 200ms, opacity 200ms ease"}"
          ></path>
        </svg>
        <div class="centre" style="opacity:${this._celebrating?0:1}">
          ${this.emoji?a`<span class="emoji" style="font-size:${Math.round(this.size*.34)}px">${this.emoji}</span>`:this.icon?a`<ha-icon .icon=${this.icon} style="--mdc-icon-size:${Math.round(this.size*.34)}px"></ha-icon>`:d}
        </div>
        ${u&&this.status==="snoozed"?a`<ha-icon class="clock" icon="mdi:clock-outline"></ha-icon>`:d}
        ${this.badge?a`<span class="badge">${this.badge}</span>`:d}
      </div>
    `}};_.styles=y`
    :host {
      display: inline-block;
      --chore-rings-track: var(--divider-color, rgba(127, 127, 127, 0.2));
    }
    .ring {
      position: relative;
      cursor: pointer;
      user-select: none;
      -webkit-user-select: none;
      touch-action: manipulation;
      -webkit-touch-callout: none;
      border-radius: 50%;
      outline: none;
      transition: opacity 300ms ease;
    }
    :host([still]) .ring {
      transition: none;
    }
    .ring:focus-visible {
      box-shadow: 0 0 0 2px var(--primary-color, #03a9f4);
    }
    .ring.dim {
      opacity: 0.5;
    }
    svg {
      width: 100%;
      height: 100%;
      transform: rotate(-90deg);
      overflow: visible;
    }
    circle {
      fill: none;
    }
    .track {
      stroke: var(--chore-rings-track);
      stroke-width: 8;
    }
    .track.outline {
      stroke: var(--chore-rings-idle);
      stroke-width: 2;
      stroke-dasharray: 4 4;
    }
    .arc {
      stroke-width: 8;
      stroke-linecap: round;
    }
    .overflow {
      stroke: var(--chore-rings-overdue);
      stroke-width: 3;
      stroke-linecap: round;
    }
    .hold {
      stroke: var(--primary-text-color);
      stroke-width: 2.5;
      opacity: 0;
    }
    .check {
      fill: none;
      stroke: var(--chore-rings-on-track);
      stroke-width: 7;
      stroke-linecap: round;
      stroke-linejoin: round;
      transform: rotate(90deg);
      transform-origin: 50px 50px;
    }
    .centre {
      position: absolute;
      inset: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      pointer-events: none;
      transition: opacity 200ms ease;
    }
    .emoji {
      line-height: 1;
    }
    .clock {
      position: absolute;
      right: 0;
      bottom: 0;
      --mdc-icon-size: 18px;
      color: var(--secondary-text-color);
    }
    .badge {
      position: absolute;
      top: -4px;
      right: -6px;
      padding: 1px 6px;
      border-radius: 10px;
      font-size: 11px;
      font-weight: 600;
      color: var(--text-primary-color, #fff);
      background: var(--chore-rings-overdue);
    }
    .pulse .arc,
    .pulse .overflow {
      animation: pulse 2s ease-in-out infinite;
    }
    @keyframes pulse {
      50% {
        opacity: 0.45;
      }
    }
  `,c([h({type:Number})],_.prototype,"progress",2),c([h()],_.prototype,"status",2),c([h()],_.prototype,"emoji",2),c([h()],_.prototype,"icon",2),c([h()],_.prototype,"badge",2),c([h()],_.prototype,"label",2),c([h({type:Number})],_.prototype,"size",2),c([h()],_.prototype,"animations",2),c([h({type:Number})],_.prototype,"index",2),c([h({type:Number,attribute:"hold-time"})],_.prototype,"holdTime",2),c([h({type:Boolean})],_.prototype,"pulse",2),c([h({type:Boolean})],_.prototype,"interactive",2),c([g()],_.prototype,"_drawn",2),c([g()],_.prototype,"_celebrating",2),c([V(".hold")],_.prototype,"_holdCircle",2),_=c([$("chore-rings-ring")],_);function _e(r,t){if(!t)return null;let e=r?.states[t]?.attributes.friendly_name;return typeof e=="string"?e:t}var E=class extends b{constructor(){super(...arguments);this.now=Date.now();this.animations="full";this.mode="details";this._snoozing=!1;this._confirmDelete=!1;this._customSnooze=""}get _lang(){return this.hass?.locale?.language??this.hass?.language??"en"}async open(e){this.mode=e,this._snoozing=!1,this._confirmDelete=!1,this._history=void 0,await this.updateComplete,this._dialog?.open||this._dialog?.showModal(),e==="details"&&this._loadHistory()}close(){this._dialog?.close()}async _loadHistory(){if(!(!this.hass||!this.chore))try{let e=await this.hass.callWS({type:"chore_rings/history",chore_id:this.chore.chore_id});this._history=e.completions}catch{this._history=[]}}updated(e){let s=e.get("chore");this._dialog?.open&&this.mode==="details"&&s&&this.chore&&s.last_completed!==this.chore.last_completed&&this._loadHistory()}async _run(e,s=!1){await e&&s&&this.close()}async _submit(e){this.hass&&(this.mode==="create"?await this._run(S(this,this.hass,"create_chore",e.detail),!0):this.chore&&await S(this,this.hass,"update_chore",{chore_id:this.chore.chore_id,...e.detail})&&(this.mode="details"))}render(){return a`<dialog
      @close=${()=>this.dispatchEvent(new CustomEvent("dialog-closed",{bubbles:!0,composed:!0}))}
      @click=${e=>e.target===this._dialog&&this.close()}
    >
      <div class="content">${this._renderContent()}</div>
    </dialog>`}_renderContent(){let e=o=>k(this._lang,o);if(this.mode==="create")return a`<h2>${e("action.create")}</h2>
        <chore-rings-form .hass=${this.hass} @form-submit=${this._submit} @form-cancel=${this.close}></chore-rings-form>`;let s=this.chore;return s?this.mode==="edit"?a`<h2>${e("action.edit")}: ${s.name}</h2>
        <chore-rings-form
          .hass=${this.hass}
          .chore=${s}
          @form-submit=${this._submit}
          @form-cancel=${()=>this.mode="details"}
        ></chore-rings-form>`:this._renderDetails(s,e):a`<p>${e("info.unknown_chore")}</p>`}_renderDetails(e,s){let o=this.hass,i=x(e,this.now),n=he(e,this.now),u=_e(o,e.last_completed_by),l=e.undo_until!==null&&Date.parse(e.undo_until)>this.now,p=e.type==="interval"&&e.repeats,m=e.paused;return a`
      <header>
        <chore-rings-ring
          .progress=${n}
          .status=${i}
          .emoji=${e.emoji}
          .icon=${e.icon}
          .badge=${me(e,this.now)}
          .size=${88}
          .animations=${this.animations}
          .label=${e.name}
          @ring-complete=${()=>ee(this,o,e.chore_id)}
        ></chore-rings-ring>
        <div>
          <h2>${e.name}</h2>
          <div class="status ${i}">${s(`status.${i}`)}</div>
          <div class="hint">${s("info.hold_to_complete")}</div>
        </div>
        <button class="icon" aria-label=${s("action.close")} @click=${this.close}>✕</button>
      </header>
      <dl>
        ${i!=="done"?a`<dt>${s("info.next_due")}</dt>
              <dd>${A(e.next_due,this.now,this._lang)} · ${new Date(e.next_due).toLocaleString(this._lang)}</dd>`:d}
        <dt>${s("info.last_done")}</dt>
        <dd>
          ${e.last_completed?a`${A(e.last_completed,this.now,this._lang)}${u?a` ${s("info.by")} ${u}`:d}`:s("info.never")}
        </dd>
        <dt>${s("info.streak")}</dt>
        <dd>${e.streak}</dd>
      </dl>
      ${e.notes?a`<p class="notes">${e.notes}</p>`:d}
      <div class="actions">
        ${i!=="done"?a`<button class="primary" @click=${()=>this._run(ee(this,o,e.chore_id))}>
              ${s("action.complete")}
            </button>`:d}
        ${l?a`<button @click=${()=>this._run(B(this,o,e.chore_id))}>${s("action.undo")}</button>`:d}
        ${i!=="done"?a`<button @click=${()=>this._snoozing=!this._snoozing}>${s("action.snooze")}</button>`:d}
        ${p?a`<button @click=${()=>this._run(de(this,o,e.chore_id))}>${s("action.skip")}</button>`:d}
        <button
          @click=${()=>this._run(S(this,o,m?"resume":"pause",{chore_id:e.chore_id}))}
        >
          ${s(m?"action.resume":"action.pause")}
        </button>
        <button @click=${()=>this.mode="edit"}>${s("action.edit")}</button>
        ${this._confirmDelete?a`<button
              class="danger"
              @click=${()=>this._run(S(this,o,"delete_chore",{chore_id:e.chore_id}),!0)}
            >
              ${s("action.confirm_delete")}
            </button>`:a`<button @click=${()=>this._confirmDelete=!0}>${s("action.delete")}</button>`}
      </div>
      ${this._snoozing?this._renderSnooze(e,s):d}
      ${this._renderHistory(e,s)}
    `}_renderSnooze(e,s){let o=this.hass,i=n=>{this._snoozing=!1,this._run(ue(this,o,e.chore_id,n))};return a`<div class="snooze">
      ${fe(this.now).map(n=>a`<button @click=${()=>i(n.until)}>${s(`snooze.${n.key}`)}</button>`)}
      <label>
        ${s("field.snooze_until")}
        <input type="datetime-local" .value=${this._customSnooze} @input=${n=>this._customSnooze=n.target.value} />
      </label>
      <button
        ?disabled=${!this._customSnooze}
        @click=${()=>{let n=te(this._customSnooze);n&&i(new Date(n))}}
      >
        ${s("snooze.custom")}
      </button>
    </div>`}_renderHistory(e,s){if(this._history===void 0)return a`<h3>${s("info.history")}</h3><p class="hint">…</p>`;if(!this._history.length)return a`<h3>${s("info.history")}</h3><p class="hint">${s("info.no_history")}</p>`;let o=lt(this._history.map(n=>n.completed_at)).slice(-20),i=ct(e);return a`<h3>${s("info.history")}</h3>
      ${o.length?this._renderChart(o,i,s):d}
      <ul class="history">
        ${this._history.slice(0,10).map(n=>a`<li>
            <span>${new Date(n.completed_at).toLocaleString(this._lang)}</span>
            <span class="hint">${_e(this.hass,n.completed_by)??""}</span>
            ${n.was_overdue_by>0?a`<span class="late">+${Math.ceil(n.was_overdue_by/86400)}d</span>`:d}
            ${n.note?a`<div class="hint">${n.note}</div>`:d}
          </li>`)}
      </ul>`}_renderChart(e,s,o){let i=Math.max(...e,s??0,1),n=100/e.length,u=s?40-s/i*36:null;return a`<figure>
      <svg viewBox="0 0 100 40" preserveAspectRatio="none" role="img" aria-label=${o("info.days_between")}>
        ${e.map((l,p)=>{let m=l/i*36,f=s!==null&&l>s*1.05;return Q`<rect x=${p*n+n*.15} y=${40-m} width=${n*.7} height=${m} rx="0.8" class=${f?"late":""}>
            <title>${l.toFixed(1)}</title></rect>`})}
        ${u!==null?Q`<line x1="0" x2="100" y1=${u} y2=${u}></line>`:d}
      </svg>
      <figcaption class="hint">
        ${o("info.days_between")}${s?a` (${o("info.planned")} ${s.toFixed(s<2?1:0)})`:d}
      </figcaption>
    </figure>`}};E.styles=y`
    dialog {
      border: none;
      border-radius: var(--ha-card-border-radius, 16px);
      padding: 0;
      width: min(480px, calc(100vw - 32px));
      max-height: calc(100vh - 48px);
      background: var(--card-background-color, #fff);
      color: var(--primary-text-color);
      box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
    }
    dialog::backdrop {
      background: rgba(0, 0, 0, 0.4);
    }
    .content {
      padding: 20px;
    }
    header {
      display: flex;
      gap: 16px;
      align-items: center;
    }
    header > div {
      flex: 1;
    }
    h2 {
      margin: 0;
      font-size: 20px;
      font-weight: 500;
    }
    h3 {
      margin: 16px 0 8px;
      font-size: 15px;
      font-weight: 500;
    }
    .status {
      font-weight: 500;
      color: var(--chore-rings-on-track);
    }
    .status.due_soon {
      color: var(--chore-rings-due-soon);
    }
    .status.due {
      color: var(--chore-rings-due);
    }
    .status.overdue {
      color: var(--chore-rings-overdue);
    }
    .status.scheduled,
    .status.paused,
    .status.out_of_season,
    .status.snoozed,
    .status.done {
      color: var(--secondary-text-color);
    }
    .hint {
      font-size: 12px;
      color: var(--secondary-text-color);
    }
    dl {
      display: grid;
      grid-template-columns: auto 1fr;
      gap: 4px 12px;
      margin: 16px 0;
      font-size: 14px;
    }
    dt {
      color: var(--secondary-text-color);
    }
    dd {
      margin: 0;
    }
    .notes {
      white-space: pre-wrap;
      font-size: 14px;
      padding: 8px 12px;
      border-radius: 8px;
      background: var(--secondary-background-color, #f5f5f5);
    }
    .actions,
    .snooze {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .snooze {
      margin-top: 8px;
      align-items: flex-end;
    }
    .snooze label {
      display: flex;
      flex-direction: column;
      font-size: 12px;
      color: var(--secondary-text-color);
    }
    input {
      font: inherit;
      padding: 6px;
      border-radius: 8px;
      border: 1px solid var(--divider-color, #ccc);
      background: var(--card-background-color, #fff);
      color: var(--primary-text-color);
    }
    button {
      font: inherit;
      font-size: 14px;
      padding: 8px 14px;
      border-radius: 8px;
      border: none;
      cursor: pointer;
      color: var(--primary-text-color);
      background: var(--secondary-background-color, #eee);
    }
    button.primary {
      background: var(--primary-color, #03a9f4);
      color: var(--text-primary-color, #fff);
    }
    button.danger {
      background: var(--error-color, #db4437);
      color: #fff;
    }
    button.icon {
      align-self: flex-start;
      background: none;
      padding: 4px 8px;
    }
    button:disabled {
      opacity: 0.5;
      cursor: default;
    }
    figure {
      margin: 0 0 8px;
    }
    svg {
      width: 100%;
      height: 64px;
    }
    rect {
      fill: var(--chore-rings-on-track);
    }
    rect.late {
      fill: var(--chore-rings-overdue);
    }
    line {
      stroke: var(--secondary-text-color);
      stroke-width: 0.4;
      stroke-dasharray: 2 1;
      vector-effect: non-scaling-stroke;
    }
    .history {
      list-style: none;
      margin: 0;
      padding: 0;
      font-size: 14px;
    }
    .history li {
      padding: 6px 0;
      border-bottom: 1px solid var(--divider-color, #eee);
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .history .late {
      color: var(--chore-rings-overdue);
      font-size: 12px;
    }
  `,c([h({attribute:!1})],E.prototype,"hass",2),c([h({attribute:!1})],E.prototype,"chore",2),c([h({type:Number})],E.prototype,"now",2),c([h()],E.prototype,"animations",2),c([h()],E.prototype,"mode",2),c([g()],E.prototype,"_history",2),c([g()],E.prototype,"_snoozing",2),c([g()],E.prototype,"_confirmDelete",2),c([g()],E.prototype,"_customSnooze",2),c([V("dialog")],E.prototype,"_dialog",2),E=c([$("chore-rings-dialog")],E);var D=class extends b{constructor(){super(...arguments);this.language="en";this.canSkip=!0;this._snooze=!1}_pick(e){this.dispatchEvent(new CustomEvent("menu-action",{detail:e,bubbles:!0,composed:!0}))}render(){let e=s=>k(this.language,s);return this._snooze?a`<div class="menu" role="menu">
        ${fe(Date.now()).map(s=>a`<button role="menuitem" @click=${()=>this._pick({snooze:s.until})}>
            ${e(`snooze.${s.key}`)}
          </button>`)}
      </div>`:a`<div class="menu" role="menu">
      <button role="menuitem" @click=${()=>this._pick("undo")}>${e("action.undo")}</button>
      <button role="menuitem" @click=${()=>this._snooze=!0}>${e("action.snooze")}</button>
      ${this.canSkip?a`<button role="menuitem" @click=${()=>this._pick("skip")}>${e("action.skip")}</button>`:d}
      <button role="menuitem" @click=${()=>this._pick("details")}>${e("action.details")}</button>
    </div>`}};D.styles=y`
    .menu {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
      padding: 4px;
      border-radius: 12px;
      background: var(--card-background-color, #fff);
      box-shadow: var(--ha-card-box-shadow, 0 2px 8px rgba(0, 0, 0, 0.25));
      animation: appear 150ms ease-out;
    }
    @media (prefers-reduced-motion: reduce) {
      .menu {
        animation: none;
      }
    }
    @keyframes appear {
      from {
        opacity: 0;
      }
    }
    button {
      font: inherit;
      font-size: 13px;
      padding: 6px 10px;
      border: none;
      border-radius: 8px;
      color: var(--primary-text-color);
      background: var(--secondary-background-color, #eee);
      cursor: pointer;
    }
    button:hover,
    button:focus-visible {
      background: var(--primary-color, #03a9f4);
      color: var(--text-primary-color, #fff);
      outline: none;
    }
  `,c([h()],D.prototype,"language",2),c([h({type:Boolean,attribute:"can-skip"})],D.prototype,"canSkip",2),c([g()],D.prototype,"_snooze",2),D=c([$("chore-rings-menu")],D);var ve=new WeakMap;function be(r,t){let e=r.connection,s=ve.get(e);if(!s){let i={listeners:new Set};s=i,ve.set(e,i),i.unsubscribe=r.connection.subscribeMessage(n=>{i.snapshot=n,i.error=void 0,i.listeners.forEach(u=>u(n))},{type:"chore_rings/subscribe"}),i.unsubscribe.catch(n=>{i.error=n?.code??"error",i.listeners.forEach(u=>u(void 0,i.error)),ve.delete(e)})}let o=s;return o.listeners.add(t),(o.snapshot||o.error)&&t(o.snapshot,o.error),()=>{o.listeners.delete(t),o.listeners.size===0&&(ve.delete(e),o.unsubscribe?.then(i=>i()).catch(()=>{}))}}var Ft=3e4,Xt=1e4,v=class extends b{constructor(){super(...arguments);this.now=Date.now();this._visible=!0;this._onVisibility=()=>this._syncClock()}setConfig(e){if(!e)throw new Error("Invalid configuration");this.config={...e}}get uiLang(){return this.hass?.locale?.language??this.hass?.language??"en"}l(e){return k(this.uiLang,e)}get animations(){return gt(this.config?.animations)}connectedCallback(){super.connectedCallback(),document.addEventListener("visibilitychange",this._onVisibility),"IntersectionObserver"in window&&(this._observer=new IntersectionObserver(e=>{this._visible=e.some(s=>s.isIntersecting),this._syncClock()}),this._observer.observe(this)),this._subscribe(),this._syncClock()}disconnectedCallback(){super.disconnectedCallback(),document.removeEventListener("visibilitychange",this._onVisibility),this._observer?.disconnect(),this._unsub?.(),this._unsub=void 0,window.clearInterval(this._timer),this._timer=void 0,window.clearTimeout(this._menuTimer)}willUpdate(e){e.has("hass")&&this._subscribe()}updated(){let e=this.config?.colors??{};for(let s of["on_track","due_soon","due","overdue"]){let o=e[s],i=`--chore-rings-${s.replace("_","-")}`;o?this.style.setProperty(i,o):this.style.removeProperty(i)}}_subscribe(){this._unsub||!this.hass||!this.isConnected||(this._unsub=be(this.hass,(e,s)=>{this.snapshot=e,this.error=s,this.now=Date.now()}))}_syncClock(){let e=this._visible&&!document.hidden&&this.isConnected;e&&this._timer===void 0?(this.now=Date.now(),this._timer=window.setInterval(()=>this.now=Date.now(),Ft)):!e&&this._timer!==void 0&&(window.clearInterval(this._timer),this._timer=void 0)}chore(e){return e?this.snapshot?.chores.find(s=>s.chore_id===e):void 0}async completeChore(e){if(!this.hass)return;this.openMenu(e.chore_id),await ee(this,this.hass,e.chore_id)||(this.menuFor=void 0)}openMenu(e){this.menuFor=e,window.clearTimeout(this._menuTimer),this._menuTimer=window.setTimeout(()=>this.menuFor=void 0,Xt)}async onMenu(e,s){this.hass&&(this.menuFor=void 0,s==="undo"?await B(this,this.hass,e.chore_id):s==="skip"?(await B(this,this.hass,e.chore_id),await de(this,this.hass,e.chore_id)):s==="details"?this.openDialog("details",e.chore_id):(await B(this,this.hass,e.chore_id),await ue(this,this.hass,e.chore_id,s.snooze)))}async openDialog(e,s){this.dialogChore=s,await this.updateComplete,await this.dialog?.open(e)}snoozeDefault(e){return S(this,this.hass,"snooze",{chore_id:e.chore_id})}renderRing(e,s,o=0){let i=x(e,this.now);return a`<div class="ring-wrap">
      <chore-rings-ring
        .progress=${he(e,this.now)}
        .status=${i}
        .emoji=${e.emoji}
        .icon=${e.icon??(e.emoji?null:"mdi:broom")}
        .badge=${me(e,this.now)}
        .size=${s}
        .index=${o}
        .animations=${this.animations}
        .holdTime=${this.config.hold_time??500}
        .pulse=${!!this.config.overdue_pulse}
        .label=${`${e.name}: ${this.l(`status.${i}`)}`}
        .interactive=${i!=="done"}
        @ring-complete=${()=>this.completeChore(e)}
        @ring-tap=${()=>this.openDialog("details",e.chore_id)}
      ></chore-rings-ring>
      ${this.menuFor===e.chore_id?a`<chore-rings-menu
            class="menu"
            .language=${this.uiLang}
            .canSkip=${e.type==="interval"&&e.repeats}
            @menu-action=${n=>this.onMenu(e,n.detail)}
          ></chore-rings-menu>`:d}
    </div>`}renderDialog(){return a`<chore-rings-dialog
      .hass=${this.hass}
      .chore=${this.chore(this.dialogChore)}
      .now=${this.now}
      .animations=${this.animations}
      @dialog-closed=${()=>this.dialogChore=void 0}
    ></chore-rings-dialog>`}renderState(){return this.error?a`<div class="empty">${this.l("info.not_set_up")}</div>`:this.snapshot?null:a`<div class="empty">${this.l("info.loading")}</div>`}static{this.baseStyles=y`
    :host {
      --chore-rings-on-track: var(--success-color, #43a047);
      --chore-rings-due-soon: var(--warning-color, #ffa600);
      --chore-rings-due: var(--accent-color, #ff9800);
      --chore-rings-overdue: var(--error-color, #db4437);
      --chore-rings-idle: var(--disabled-text-color, #9e9e9e);
    }
    ha-card {
      overflow: visible;
    }
    .card-header {
      padding: 16px 16px 0;
      font-size: 20px;
      font-weight: 500;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .ring-wrap {
      position: relative;
      display: inline-flex;
      justify-content: center;
    }
    .menu {
      position: absolute;
      top: calc(100% + 4px);
      z-index: 5;
      min-width: 180px;
    }
    .empty {
      padding: 16px;
      color: var(--secondary-text-color);
      text-align: center;
    }
    .add {
      font: inherit;
      border: none;
      border-radius: 50%;
      width: 36px;
      height: 36px;
      font-size: 22px;
      line-height: 1;
      cursor: pointer;
      color: var(--text-primary-color, #fff);
      background: var(--primary-color, #03a9f4);
    }
    .name {
      font-size: 14px;
      line-height: 1.2;
      text-align: center;
      overflow-wrap: anywhere;
    }
    .sub {
      font-size: 12px;
      color: var(--secondary-text-color);
      text-align: center;
    }
  `}};c([h({attribute:!1})],v.prototype,"hass",2),c([g()],v.prototype,"config",2),c([g()],v.prototype,"snapshot",2),c([g()],v.prototype,"error",2),c([g()],v.prototype,"now",2),c([g()],v.prototype,"menuFor",2),c([g()],v.prototype,"dialogChore",2),c([V("chore-rings-dialog")],v.prototype,"dialog",2);var je=80,Gt=["overdue","today","week","later"],F=class extends v{static getConfigElement(){return document.createElement("chore-rings-agenda-card-editor")}static getStubConfig(){return{show_add:!0}}getCardSize(){return Math.max(3,(this.snapshot?.chores.length??4)+1)}getGridOptions(){return{columns:6,min_columns:4}}_down(t,e){t.pointerType==="mouse"&&t.button!==0||t.target.closest("chore-rings-ring, chore-rings-menu")||(this._drag={id:e.chore_id,x0:t.clientX,y0:t.clientY,dx:0,locked:!1})}_move(t){let e=this._drag;if(!e)return;let s=t.clientX-e.x0,o=t.clientY-e.y0;if(!e.locked){if(Math.abs(o)>12&&Math.abs(o)>Math.abs(s)){this._drag=void 0;return}Math.abs(s)>12&&(e.locked=!0,t.currentTarget.setPointerCapture?.(t.pointerId))}this._drag={...e,dx:s}}async _up(t){let e=this._drag;if(this._drag=void 0,!(!e||e.id!==t.chore_id)){if(!e.locked){this.openDialog("details",t.chore_id);return}e.dx>=je&&x(t,this.now)!=="done"?(window.dispatchEvent(new CustomEvent("haptic",{detail:"success"})),await this.completeChore(t)):e.dx<=-je&&(window.dispatchEvent(new CustomEvent("haptic",{detail:"light"})),await this.snoozeDefault(t))}}render(){let t=this.renderState();if(t)return a`<ha-card>${t}</ha-card>`;let e=pe(this.snapshot.chores,this.config,this.now),s=nt(e,this.now),o=this.config.ring_size??40,i=0;return a`<ha-card>
      ${this.config.title||this.config.show_add?a`<div class="card-header">
            <span>${this.config.title??""}</span>
            ${this.config.show_add?a`<button class="add" aria-label=${this.l("action.create")} @click=${()=>this.openDialog("create")}>+</button>`:d}
          </div>`:d}
      <div class="content">
        ${e.length?Gt.filter(n=>s[n].length).map(n=>a`<section>
                <h3 class=${n}>${this.l(`agenda.${n}`)}</h3>
                ${s[n].map(u=>this._row(u,o,i++))}
              </section>`):a`<div class="empty">${this.config.hide_on_track?this.l("info.all_done"):this.l("info.no_chores")}</div>`}
      </div>
      ${this.renderDialog()}
    </ha-card>`}_row(t,e,s){let o=x(t,this.now),i=this._drag?.id===t.chore_id&&this._drag.locked?this._drag.dx:0,n=i>0?"done":i<0?"snooze":"",u=Math.abs(i)>=je;return a`<div class="row-wrap ${n} ${u?"armed":""}">
      <div class="under">
        <span>${this.l("action.complete")}</span><span>${this.l("action.snooze")}</span>
      </div>
      <div
        class="row ${this.config.compact?"compact":""}"
        style="transform:translateX(${i}px);${i?"transition:none":""}"
        @pointerdown=${l=>this._down(l,t)}
        @pointermove=${this._move}
        @pointerup=${()=>this._up(t)}
        @pointercancel=${()=>this._drag=void 0}
      >
        ${this.renderRing(t,e,s)}
        <div class="text">
          <div class="title">${t.name}</div>
          <div class="sub">
            ${o==="scheduled"||o==="paused"||o==="out_of_season"||o==="snoozed"?this.l(`status.${o}`):A(t.next_due,this.now,this.uiLang)}
          </div>
        </div>
      </div>
    </div>`}};F.styles=[v.baseStyles,y`
      .content {
        padding: 4px 0 12px;
      }
      h3 {
        margin: 12px 16px 4px;
        font-size: 13px;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: var(--secondary-text-color);
      }
      h3.overdue {
        color: var(--chore-rings-overdue);
      }
      .row-wrap {
        position: relative;
        overflow: visible;
      }
      .under {
        position: absolute;
        inset: 0;
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0 16px;
        font-size: 13px;
        font-weight: 500;
        color: var(--text-primary-color, #fff);
        opacity: 0;
        transition: opacity 150ms ease;
      }
      .row-wrap.done .under,
      .row-wrap.snooze .under {
        opacity: 0.6;
      }
      .row-wrap.armed .under {
        opacity: 1;
      }
      .row-wrap.done .under {
        background: var(--chore-rings-on-track);
      }
      .row-wrap.snooze .under {
        background: var(--chore-rings-due-soon);
        justify-content: flex-end;
      }
      .row-wrap.done .under span:last-child,
      .row-wrap.snooze .under span:first-child {
        display: none;
      }
      .row {
        position: relative;
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 6px 16px;
        background: var(--card-background-color, var(--ha-card-background, #fff));
        cursor: pointer;
        touch-action: pan-y;
        user-select: none;
        transition: transform 200ms ease;
      }
      .row.compact {
        padding: 2px 16px;
      }
      .text {
        min-width: 0;
        flex: 1;
      }
      .title {
        font-size: 15px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .sub {
        text-align: left;
      }
      .menu {
        left: 0;
      }
      @media (prefers-reduced-motion: reduce) {
        .row {
          transition: none;
        }
      }
    `],c([g()],F.prototype,"_drag",2),F=c([$("chore-rings-agenda-card")],F);var se=class extends v{static getConfigElement(){return document.createElement("chore-rings-grid-card-editor")}static getStubConfig(){return{group_by_area:!0,show_add:!0}}getCardSize(){return Math.max(2,Math.ceil((this.snapshot?.chores.length??4)/4)*2)}getGridOptions(){return{columns:12,min_columns:6}}_areaName(t){return t?this.hass?.areas?.[t]?.name??t:this.l("info.no_area")}render(){let t=this.renderState();if(t)return a`<ha-card>${t}</ha-card>`;let e=pe(this.snapshot.chores,this.config,this.now),s=this.config.ring_size??(this.config.compact?56:80),o=this.config.group_by_area!==!1,i=0,n=p=>a`<div class="grid ${this.config.compact?"compact":""}" style="--ring-size:${s}px">
        ${p.map(m=>this._tile(m,s,i++))}
      </div>`,u=this.config.title||this.config.show_add?a`<div class="card-header">
            <span>${this.config.title??""}</span>
            ${this.config.show_add?a`<button class="add" aria-label=${this.l("action.create")} @click=${()=>this.openDialog("create")}>+</button>`:d}
          </div>`:d,l;return e.length?o?l=[...at(e)].map(([p,m])=>a`<section>
          <h3>${this._areaName(p)}</h3>
          ${n(m)}
        </section>`):l=n(e):l=a`<div class="empty">
        ${this.config.hide_on_track?this.l("info.all_done"):this.l("info.no_chores")}
      </div>`,a`<ha-card>
      ${u}
      ${this.snapshot.household_paused?a`<div class="banner">${this.l("info.vacation")}</div>`:d}
      <div class="content">${l}</div>
      ${this.renderDialog()}
    </ha-card>`}_tile(t,e,s){let o=x(t,this.now);return a`<div class="tile">
      ${this.renderRing(t,e,s)}
      ${this.config.show_labels===!1?d:a`<div class="name">${t.name}</div>
            ${this.config.compact?d:a`<div class="sub">
                  ${o==="scheduled"||o==="paused"||o==="out_of_season"?this.l(`status.${o}`):A(t.next_due,this.now,this.uiLang)}
                </div>`}`}
    </div>`}};se.styles=[v.baseStyles,y`
      .content {
        padding: 8px 16px 16px;
      }
      h3 {
        margin: 12px 0 8px;
        font-size: 14px;
        font-weight: 500;
        color: var(--secondary-text-color);
      }
      .grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(calc(var(--ring-size) + 24px), 1fr));
        gap: 16px 8px;
      }
      .grid.compact {
        gap: 8px 4px;
      }
      .tile {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 4px;
        min-width: 0;
      }
      .banner {
        margin: 8px 16px 0;
        padding: 6px 10px;
        border-radius: 8px;
        font-size: 13px;
        background: var(--secondary-background-color, #eee);
      }
    `],se=c([$("chore-rings-grid-card")],se);var oe=class extends v{static getConfigElement(){return document.createElement("chore-rings-card-editor")}static getStubConfig(){return{chore_id:""}}getCardSize(){return 4}getGridOptions(){return{columns:6,rows:4,min_columns:3,min_rows:2}}render(){let t=this.renderState();if(t)return a`<ha-card>${t}</ha-card>`;if(!this.config.chore_id)return a`<ha-card><div class="empty">${this.l("info.choose_chore")}</div></ha-card>`;let e=this.chore(this.config.chore_id);if(!e)return a`<ha-card><div class="empty">${this.l("info.unknown_chore")}</div></ha-card>`;let s=x(e,this.now),o=_e(this.hass,e.last_completed_by);return a`<ha-card>
      ${this.config.title?a`<div class="card-header">${this.config.title}</div>`:d}
      <div class="body">
        ${this.renderRing(e,this.config.ring_size??140)}
        ${this.config.show_labels===!1?d:a`<div class="title">${e.name}</div>`}
        <div class="status ${s}">${this.l(`status.${s}`)}</div>
        ${s!=="done"?a`<div class="sub">${this.l("info.next_due")}: ${A(e.next_due,this.now,this.uiLang)}</div>`:d}
        <div class="sub">
          ${this.l("info.last_done")}:
          ${e.last_completed?a`${A(e.last_completed,this.now,this.uiLang)}${o?` ${this.l("info.by")} ${o}`:""}`:this.l("info.never")}
        </div>
      </div>
      ${this.renderDialog()}
    </ha-card>`}};oe.styles=[v.baseStyles,y`
      .body {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 4px;
        padding: 16px;
      }
      .title {
        margin-top: 8px;
        font-size: 18px;
        font-weight: 500;
        text-align: center;
      }
      .status {
        font-size: 14px;
        font-weight: 500;
        color: var(--chore-rings-on-track);
      }
      .status.due_soon {
        color: var(--chore-rings-due-soon);
      }
      .status.due {
        color: var(--chore-rings-due);
      }
      .status.overdue {
        color: var(--chore-rings-overdue);
      }
      .status.scheduled,
      .status.paused,
      .status.out_of_season,
      .status.snoozed,
      .status.done {
        color: var(--secondary-text-color);
      }
    `],oe=c([$("chore-rings-card")],oe);var Wt=["on_track","due_soon","due","overdue","snoozed","scheduled","paused","out_of_season"],H=class extends b{constructor(){super(...arguments);this.chores=[];this._label=e=>k(this.uiLang,`editor.${e.name}`)}setConfig(e){this.config=e}get uiLang(){return this.hass?.locale?.language??this.hass?.language??"en"}willUpdate(e){e.has("hass")&&this.hass&&!this._unsub&&(this._unsub=be(this.hass,s=>this.chores=s?.chores??[]))}disconnectedCallback(){super.disconnectedCallback(),this._unsub?.(),this._unsub=void 0}choreOptions(){return this.chores.map(e=>({value:e.chore_id,label:e.emoji?`${e.emoji} ${e.name}`:e.name})).sort((e,s)=>e.label.localeCompare(s.label))}commonDisplay(){let e=s=>k(this.uiLang,s);return[{name:"animations",selector:{select:{mode:"dropdown",options:["full","reduced","off"].map(s=>({value:s,label:e(`editor.animations_${s}`)}))}}},{type:"grid",name:"",schema:[{name:"hold_time",selector:{number:{min:200,max:3e3,step:100,mode:"box",unit_of_measurement:"ms"}}},{name:"overdue_pulse",selector:{boolean:{}}}]}]}filters(){let e=s=>k(this.uiLang,s);return[{name:"chores",selector:{select:{multiple:!0,mode:"dropdown",options:this.choreOptions()}}},{name:"area",selector:{area:{multiple:!0}}},{name:"label",selector:{label:{multiple:!0}}},{name:"status",selector:{select:{multiple:!0,mode:"dropdown",options:Wt.map(s=>({value:s,label:e(`status.${s}`)}))}}},{type:"grid",name:"",schema:[{name:"sort",selector:{select:{mode:"dropdown",options:["urgency","name","next_due"].map(s=>({value:s,label:e(`editor.sort_${s}`)}))}}},{name:"max_items",selector:{number:{min:1,max:100,mode:"box"}}},{name:"hide_on_track",selector:{boolean:{}}},{name:"show_scheduled",selector:{boolean:{}}}]}]}_changed(e){let s={...e.detail.value};for(let[o,i]of Object.entries(s))(i===""||i===void 0||Array.isArray(i)&&!i.length)&&delete s[o];this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:s},bubbles:!0,composed:!0}))}render(){return!this.hass||!this.config?a``:a`<ha-form
      .hass=${this.hass}
      .data=${this.config}
      .schema=${this.schema()}
      .computeLabel=${this._label}
      @value-changed=${this._changed}
    ></ha-form>`}};c([h({attribute:!1})],H.prototype,"hass",2),c([g()],H.prototype,"config",2),c([g()],H.prototype,"chores",2);var $e=class extends H{schema(){return[{name:"chore_id",required:!0,selector:{select:{mode:"dropdown",options:this.choreOptions()}}},{name:"title",selector:{text:{}}},{type:"grid",name:"",schema:[{name:"ring_size",selector:{number:{min:60,max:300,mode:"box",unit_of_measurement:"px"}}},{name:"show_labels",selector:{boolean:{}}}]},...this.commonDisplay()]}};$e=c([$("chore-rings-card-editor")],$e);var ye=class extends H{schema(){return[{name:"title",selector:{text:{}}},...this.filters(),{type:"grid",name:"",schema:[{name:"ring_size",selector:{number:{min:32,max:200,mode:"box",unit_of_measurement:"px"}}},{name:"group_by_area",selector:{boolean:{}}},{name:"show_labels",selector:{boolean:{}}},{name:"compact",selector:{boolean:{}}},{name:"show_add",selector:{boolean:{}}}]},...this.commonDisplay()]}};ye=c([$("chore-rings-grid-card-editor")],ye);var xe=class extends H{schema(){return[{name:"title",selector:{text:{}}},...this.filters(),{type:"grid",name:"",schema:[{name:"ring_size",selector:{number:{min:24,max:96,mode:"box",unit_of_measurement:"px"}}},{name:"compact",selector:{boolean:{}}},{name:"show_add",selector:{boolean:{}}}]},...this.commonDisplay()]}};xe=c([$("chore-rings-agenda-card-editor")],xe);var Yt="0.2.0",_t=navigator.language;window.customCards=window.customCards??[];for(let[r,t]of[["chore-rings-card","ring"],["chore-rings-grid-card","grid"],["chore-rings-agenda-card","agenda"]])window.customCards.some(e=>e.type===r)||window.customCards.push({type:r,name:k(_t,`card.${t}`),description:k(_t,`card.${t}_description`),preview:!0,documentationURL:"https://github.com/GLabs-lt/hass-chore-rings"});console.info(`%c CHORE-RINGS-CARDS %c ${Yt} `,"color: white; background: #2e7d32","");export{Yt as CARD_VERSION};
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/lit-html.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-element/lit-element.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/decorators/custom-element.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/decorators/property.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/decorators/state.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/decorators/event-options.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/decorators/base.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/decorators/query.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/decorators/query-all.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/decorators/query-async.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/decorators/query-assigned-elements.js:
  (**
   * @license
   * Copyright 2021 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/decorators/query-assigned-nodes.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
