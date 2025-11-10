from kfp import dsl, compiler
import kfp
def create_custom_component(name, image, command_args):
    @dsl.container_component
    def dynamic_component():
        return dsl.ContainerSpec(
            image='alpine', command=['echo'], args=[f'Hello, {name}!']
        )
    return dynamic_component


dsl.InputPath()
# 生成不同组件实例
preprocess = create_custom_component('preprocess', 'preprocess-image:v1', ['--mode=clean'])
train = create_custom_component('train', 'train-image:v2', ['--epochs=50'])

@dsl.pipeline(
    name='factory-build',
    description='Builds a Kubeflow Pipeline',
)
def factory_build_pipeline():
    step1 = train()
    step2 = preprocess()
    step1.after(step2)

if __name__ == '__main__':
    compiler.Compiler().compile(factory_build_pipeline, 'factory-build.yaml')