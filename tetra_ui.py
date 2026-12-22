"""Interactive tetrahedral boundary and cutaway rendering."""
import json
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from ui_language import language_choice
from ui_language import present,error_text,translate,progress_text
from cae_tetra import boundary_faces

def tetra_view(folder,t):
    with np.load(folder/'tetra.npz',allow_pickle=False) as data:
        points,tets,bodies=data['points'],data['tetrahedra'],data['bodies']
    from cad_dimensions import NAMES_CN
    parts=json.loads((folder/'geometry.json').read_text())['parts']
    visible=language_choice('multiselect',t('Visible parts','可见部件'),list(range(1,len(parts)+1)),
        default=list(range(1,len(parts)+1)),format_func=lambda i:NAMES_CN[i-1] if t('EN','CN')=='CN' else parts[i-1]['name'],key='tetra_visible_parts',t=t)
    cut=st.slider(t('Cavity cutaway (%)','腔长剖切 (%)'),1,100,100,key='tetra_cut')
    edges=st.toggle(t('Element edges','单元边线'),value=True,key='tetra_edges')
    centroid=points[tets].mean(axis=1)
    keep=centroid[:,0]<=points[:,0].min()+np.ptp(points[:,0])*cut/100
    keep&=np.isin(bodies,visible)
    if not keep.any():
        if not visible:
            st.info(t('No parts are visible. Select one or more parts to display the mesh.',
                      '当前没有可见部件。请选择一个或多个部件以显示网格。'))
        else:
            st.info(t('No elements in this slice. Increase the cutaway fraction.','此剖切范围无单元，请增大比例。'))
        return
    subset=tets[keep];labels=bodies[keep];faces=boundary_faces(subset,labels)
    triangles=np.array([face for face,_ in faces]);values=[int(labels[parents[0]]) for _,parents in faces]
    fig=go.Figure(go.Mesh3d(x=points[:,0],y=points[:,1],z=points[:,2],
        i=triangles[:,0],j=triangles[:,1],k=triangles[:,2],intensity=values,intensitymode='cell',
        colorscale='Turbo',cmin=1,cmax=15,showscale=False,flatshading=True))
    if edges:
        wire=points[triangles[:,[0,1,2,0]]]
        wire=np.concatenate([wire,np.full((len(wire),1,3),np.nan)],axis=1).reshape(-1,3)
        fig.add_trace(go.Scatter3d(x=wire[:,0],y=wire[:,1],z=wire[:,2],mode='lines',line=dict(color='#263747',width=1),showlegend=False,hoverinfo='skip'))
    fig.update_layout(height=560,margin=dict(l=0,r=0,t=0,b=0),scene=dict(aspectmode='data',
        xaxis_title=translate('Cavity (µm)',t("EN","CN")),yaxis_title=translate('Width (µm)',t("EN","CN")),zaxis_title=translate('Height (µm)',t("EN","CN"))),uirevision=str(folder))
    st.plotly_chart(fig,width='stretch',key='tetra_view')
    st.caption(t('Triangular faces of tetrahedral volume elements. Cutaway reveals the interior mesh.',
                 '显示四面体体单元的三角面；剖切可查看内部网格。'))
