package dqn

import (
	"context"
	"strings"

	v1 "k8s.io/api/core/v1"
	"k8s.io/apimachinery/pkg/runtime"
	framework "k8s.io/kubernetes/pkg/scheduler/framework"
)

const (
	// Name is the name of the plugin used in the plugin registry and configurations.
	Name = "LLM-scheduler"
)

type LLMPlugin struct {
	choose string
	handle framework.Handle
}

// var _ framework.PreFilterPlugin = LLMPlugin{}
var _ framework.FilterPlugin = LLMPlugin{}

func (dp LLMPlugin) Name() string {
	return Name
}

// func (dp LLMPlugin) PreFilter(ctx context.Context, cycleState *framework.CycleState, pod *v1.Pod) *framework.Status {
// 	fmt.Printf("[INFO] Prefilter pod: %v\n\n", pod.Name)
// 	return framework.NewStatus(framework.Success, "")
// }

// func (dp LLMPlugin) PreFilterExtensions() framework.PreFilterExtensions {
// 	return nil
// }

func (dp LLMPlugin) Filter(ctx context.Context, cycleState *framework.CycleState, pod *v1.Pod, nodeInfo *framework.NodeInfo) *framework.Status {
	if nodeInfo.Node().Labels["fault"] == "True" {
		return framework.NewStatus(framework.Unschedulable)
	}
	if strings.Contains(pod.Name, "system-container-impl") {
		if strings.Contains(pod.Name, "fog") {
			if nodeInfo.Node().Name == "ubuntu-server" {
				return framework.NewStatus(framework.Unschedulable)
			} else {
				return framework.NewStatus(framework.Success)
			}
		} else {
			if nodeInfo.Node().Name == "ubuntu-server" {
				return framework.NewStatus(framework.Success)
			} else {
				return framework.NewStatus(framework.Unschedulable)
			}
		}
	} else {
        if nodeInfo.Node().Name == "ubuntu-server" {
            return framework.NewStatus(framework.Unschedulable)
        } else {
            return framework.NewStatus(framework.Success)
        }
	}
}

func New(configuration runtime.Object, h framework.Handle) (framework.Plugin, error) {
	return &LLMPlugin{choose: "", handle: h}, nil
}
