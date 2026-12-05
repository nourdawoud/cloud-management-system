"""Local-only Streamlit dashboard. Run from the project root."""
import streamlit as st
from cloudsphere import docker_ops as docker, vm_ops as vm
from cloudsphere.commands import health
from cloudsphere import registry, monitoring

st.set_page_config(page_title='CloudSphere | Development', layout='wide')
st.title('CloudSphere — Cloud Management')
st.caption('Local cloud management development release | QEMU + Docker | Use on a trusted computer only.')
menu = st.sidebar.radio('Operation', ['Environment check','Create VM (Interactive)',
    'Create VM from Config File','Create Dockerfile','Build Docker Image','List Local Docker Images',
    'Search Local Docker Image','Search DockerHub Images','Pull Docker Image','List Running Containers',
    'List All Containers','Stop Container','Delete Container',
    'Manage VMs','Run Container','Start / Restart Container','Container Logs','Container Stats','Remove Docker Image','Resource Monitor','Resource Advisor'])

def perform(operation, *args, success=None, **kwargs):
    try:
        with st.spinner('Running operation...'):
            value = operation(*args, **kwargs)
        if success:
            st.success(success)
        if isinstance(value, list):
            if value:
                st.dataframe(value, use_container_width=True)
            else:
                st.info('No matching records found.')
        elif isinstance(value, dict):
            st.json(value)
        elif value:
            st.code(str(value))
    except Exception as e:
        st.error(str(e))

st.header(menu)
if menu == 'Environment check':
    st.write('Check each prerequisite independently. Docker CLI installation alone does not mean Docker Engine is running.')
    if st.button('Check environment'):
        for name, (ok, detail) in health().items():
            (st.success if ok else st.error)(f'{name}: {detail}')
elif menu == 'Create VM (Interactive)':
    st.info('Provide a downloaded OS ISO. A local QEMU window opens on the host, not inside the browser.')
    name = st.text_input('VM name', 'ubuntu-test')
    a,b,c = st.columns(3)
    cpu = a.number_input('CPU cores', 1, 64, 2)
    memory = b.number_input('RAM (MB)', 256, 262144, 2048, step=256)
    disk = c.text_input('Disk size', '10G')
    iso = st.text_input('Absolute ISO path')
    if st.button('Create and launch'):
        perform(vm.create_vm,cpu,memory,disk,iso,name,success='QEMU process survived its initial startup check. Verify the OS in its window.')
elif menu == 'Create VM from Config File':
    st.caption('Use configs/vm.example.txt as a template; provide the local ISO path.')
    uploaded = st.file_uploader('VM configuration', type=['txt','conf'])
    if st.button('Create and launch from config', disabled=uploaded is None):
        try:
            settings = vm.parse_config(uploaded.getvalue().decode('utf-8-sig'))
            perform(vm.create_vm, **settings, success='QEMU process survived its initial startup check. Verify the OS in its window.')
        except Exception as e:
            st.error(str(e))
elif menu == 'Create Dockerfile':
    folder = st.text_input('Existing save directory')
    content = st.text_area('Dockerfile contents', 'FROM alpine:3.22\nCMD ["echo", "CloudSphere"]')
    overwrite = st.checkbox('Allow replacing existing Dockerfile')
    if st.button('Generate'):
        perform(docker.create_dockerfile,folder,content,overwrite,success='Dockerfile saved.')
elif menu == 'Build Docker Image':
    path = st.text_input('Dockerfile path')
    name = st.text_input('Image name:tag','cloudsphere-demo:1')
    if st.button('Build'):
        perform(docker.build_image,path,name,success='Image build completed.')
elif menu == 'List Local Docker Images':
    if st.button('Show images'):
        perform(docker.list_images)
elif menu == 'Search Local Docker Image':
    query = st.text_input('Repository name or tag')
    if st.button('Search'):
        perform(docker.search_local_images,query)
elif menu == 'Search DockerHub Images':
    query = st.text_input('Image name')
    if st.button('Search Docker Hub'):
        perform(docker.search_dockerhub,query)
elif menu == 'Pull Docker Image':
    image = st.text_input('Image name:tag','alpine:3.22')
    if st.button('Pull'):
        perform(docker.pull_image,image,success='Image pull completed.')
elif menu in ('List Running Containers','List All Containers'):
    if st.button('List containers'):
        perform(docker.list_containers,menu == 'List All Containers')
elif menu in ('Stop Container','Delete Container'):
    cid = st.text_input('Container ID or name')
    confirmed = st.checkbox('Confirm operation on this container')
    if st.button('Stop' if menu == 'Stop Container' else 'Delete', disabled=not confirmed):
        fn = docker.stop_container if menu == 'Stop Container' else docker.delete_container
        perform(fn,cid,success='Docker operation completed.')

elif menu == 'Manage VMs':
    st.caption('Only VMs created by this release are registered. Running means QEMU process alive, not guest health.')
    rows = registry.list_vms()
    if rows:
        st.dataframe(rows)
        ids = [r['id'] for r in rows if r['status'] != 'Invalid metadata']
        if ids:
            vm_id = st.selectbox('VM ID',ids)
            boot_iso = st.checkbox('Boot ISO instead of installed disk',value=True)
            if st.button('Start stopped VM'):
                perform(registry.start_vm,vm_id,boot_iso=boot_iso)
            st.info('For normal shutdown, use sudo poweroff in the guest. Forced termination risks data loss.')
            force = st.checkbox('I understand forced termination may corrupt data')
            if st.button('Force stop VM',disabled=not force):
                perform(registry.force_stop,vm_id)
            delete = st.checkbox('Permanently delete selected VM and its virtual disk')
            if st.button('Delete stopped VM',disabled=not delete):
                perform(registry.delete_vm,vm_id)
        st.button('Refresh VM status')
    else:
        st.info('No registered VMs yet. Create a VM using this release.')
elif menu == 'Run Container':
    st.caption('Uses an already downloaded image. Published ports bind to localhost only.')
    image = st.text_input('Local image:tag','cloudsphere-web:v1')
    name = st.text_input('Container name','cloudsphere-demo')
    cpu = st.number_input('CPU limit',0.1,64.0,1.0,step=0.1)
    memory = st.number_input('Memory limit (MB)',16,262144,256,step=16)
    host_port = st.number_input('Host port (0 = no published port)',0,65535,8080)
    guest_port = st.number_input('Container port',1,65535,80)
    if st.button('Run container'):
        perform(docker.run_container,image,name,cpu,memory,host_port,guest_port,success='Docker accepted launch; verify running status.')
elif menu == 'Start / Restart Container':
    name = st.text_input('Container ID or name')
    if st.button('Start'):
        perform(docker.start_container,name)
    if st.button('Restart'):
        perform(docker.restart_container,name)
elif menu == 'Container Logs':
    name = st.text_input('Container ID or name')
    if st.button('Show last 100 lines'):
        perform(docker.container_logs,name)
elif menu == 'Container Stats':
    if st.button('Read current stats'):
        perform(docker.container_stats)
elif menu == 'Remove Docker Image':
    image = st.text_input('Image name:tag')
    confirm = st.checkbox('Confirm image removal')
    if st.button('Remove image',disabled=not confirm):
        perform(docker.remove_image,image)
elif menu == 'Resource Monitor':
    st.caption('Host snapshot; network counters are cumulative, not transfer rates. Docker Engine memory is separate on Windows.')
    st.button('Refresh snapshot')
    try:
        data = monitoring.snapshot()
        a,b,c = st.columns(3)
        a.metric('CPU',f"{data['cpu_percent']}%")
        b.metric('RAM',f"{data['ram_percent']}%")
        c.metric('Disk',f"{data['disk_percent']}%")
        st.json(data)
    except Exception as exc:
        st.error(str(exc))
elif menu == 'Resource Advisor':
    st.caption('Rule-based prototype, not ML. Advice is not enforced and is not a resource reservation.')
    cpu = st.number_input('Requested vCPU',1,64,1)
    memory = st.number_input('Requested RAM (MB)',256,262144,512,step=256)
    reserve = st.number_input('Host reserve (MB)',512,32768,1024,step=256)
    if st.button('Evaluate request'):
        try:
            st.json(monitoring.recommend(cpu,memory,monitoring.snapshot(),reserve))
        except Exception as exc:
            st.error(str(exc))
